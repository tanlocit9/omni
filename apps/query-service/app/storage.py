from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from minio.error import S3Error
from py_common.storage.adapters import create_minio_client
from py_common.storage.adapters.minio import MinioStorageAdapter
from py_common.storage.global_metadata import (
    GlobalDatasetMetadata,
    GlobalMetadataDocument,
    GlobalMetadataReader,
    GlobalPartitionMetadata,
)
from py_common.storage.providers import StorageProvider
from py_common.storage.registry import StorageProviderRegistry
from urllib3.exceptions import HTTPError

from app.models import DatasetRef
from app.settings import QueryServiceSettings


@dataclass(frozen=True)
class ResolvedDataset:
    view_name: str
    manifest: GlobalPartitionMetadata
    paths: list[str]
    include_filename: bool = False
    frame: Any = None


def create_storage_registry(settings: QueryServiceSettings) -> StorageProviderRegistry:
    client = create_minio_client(settings.minio)
    return StorageProviderRegistry(adapters=[MinioStorageAdapter(client)])


class DatasetResolver:
    """Resolve logical identities from one validated global metadata document."""

    def __init__(
        self,
        reader: GlobalMetadataReader,
        settings: QueryServiceSettings,
        parquet_storage=None,
        stat_version: Callable[[str, str], str | None] | None = None,
    ) -> None:
        self._reader = reader
        self._settings = settings
        self._parquet_storage = parquet_storage
        self._stat_version = stat_version

    async def resolve_many(
        self, refs: list[DatasetRef], *, document: GlobalMetadataDocument | None = None
    ) -> list[ResolvedDataset]:
        resolved = await self.resolve_metadata_many(refs, document=document)
        return [
            await self.load_resolved(ref.dataset, item)
            for ref, item in zip(refs, resolved, strict=True)
        ]

    async def resolve_metadata_many(
        self, refs: list[DatasetRef], *, document: GlobalMetadataDocument | None = None
    ) -> list[ResolvedDataset]:
        if document is None:
            document = await self._reader.read()
        resolved = []
        for ref in refs:
            manifest = document.resolve(ref.dataset, ref.partition)
            if manifest is None or manifest.status != "READY":
                raise ValueError(f"Dataset {ref.dataset!r} partition is not READY")
            if ref.data_version and manifest.dataVersion != ref.data_version:
                raise ValueError(
                    f"Dataset {ref.dataset!r} current version no longer matches request"
                )
            if getattr(manifest, "canonicalPath", None) is not None:
                if self._settings.query_storage_scheme != "s3":
                    raise ValueError(
                        "PostgreSQL snapshot authority requires the S3 reader; "
                        "local-file cutover is not supported"
                    )
                if self._parquet_storage is None:
                    raise ValueError("Snapshot validation is unavailable")
            resolved.append(
                ResolvedDataset(
                    view_name=ref.view_name,
                    manifest=manifest,
                    paths=[self._physical_path(manifest.path)],
                )
            )
        return resolved

    async def load_resolved(
        self, dataset: str, resolved: ResolvedDataset
    ) -> ResolvedDataset:
        manifest = resolved.manifest
        if getattr(manifest, "canonicalPath", None) is None:
            return resolved
        frame = await self._parquet_storage.read_bound_dataframe(
            dataset, manifest, manifest.dataVersion
        )
        if manifest.workScope or manifest.workProofs:
            from py_common.storage.work_rows import select_rows

            scopes = [proof["workScope"] for proof in manifest.workProofs] or [
                manifest.workScope
            ]
            keys = {
                tuple(sorted(row_key.items()))
                for scope in scopes
                for row_key in scope["rowKeys"]
            }
            frame = select_rows(
                dataset, frame, {"rowKeys": [dict(key) for key in sorted(keys)]}
            )
        return replace(resolved, frame=frame)

    async def read_verified_frame(
        self, dataset: str, manifest: GlobalPartitionMetadata
    ):
        """Read an immutable container after validating its exact work proof."""
        if (
            self._parquet_storage is None
            or not manifest.workScope
            or not manifest.storageVersionId
        ):
            raise ValueError("Exact immutable work proof is required")
        return await self._parquet_storage.read_bound_dataframe(
            dataset, manifest, manifest.dataVersion
        )

    def cache_coordinates(
        self, datasets: list[ResolvedDataset]
    ) -> set[tuple[str, str]]:
        coordinates: set[tuple[str, str]] = set()
        if self._stat_version is None:
            return coordinates
        for dataset in datasets:
            manifest = dataset.manifest
            if not manifest.canonicalPath or not manifest.storageVersionId:
                return set()
            coordinates.add((manifest.path, manifest.storageVersionId))
            for proof in manifest.workProofs:
                version = proof.get("storageVersionId")
                if not version:
                    return set()
                coordinates.add((manifest.path, version))
        return coordinates

    async def cached_bytes_available(self, coordinates: set[tuple[str, str]]) -> bool:
        """Check all immutable objects behind a previously validated cache entry."""
        if not coordinates or self._stat_version is None:
            return False
        for path, version in sorted(coordinates):
            try:
                actual_version = await asyncio.to_thread(
                    self._stat_version, path, version
                )
            except OSError, HTTPError, S3Error:
                return False
            if actual_version != version:
                return False
        return True

    def _physical_path(self, logical_path: str) -> str:
        if logical_path.startswith("/") or ".." in logical_path.split("/"):
            raise ValueError("Metadata contains an invalid logical data path")
        if self._settings.query_storage_scheme == "file":
            root = self._settings.query_local_data_root
            if not root:
                raise ValueError("query_local_data_root is required for file storage")
            candidate = (Path(root) / logical_path).resolve()
            root_path = Path(root).resolve()
            if not candidate.is_relative_to(root_path):
                raise ValueError("Resolved path escapes the configured data root")
            return str(candidate)
        return f"s3://{self._settings.minio.bucket}/{logical_path}"


class DatasetCatalogService:
    """Browser-safe metadata discovery backed by the global document."""

    def __init__(self, reader: GlobalMetadataReader) -> None:
        self._reader = reader
        self._dashboard_read: asyncio.Task[GlobalMetadataDocument] | None = None

    async def dashboard_document(self, timeout: float) -> GlobalMetadataDocument:
        # Share the current read across widgets without retaining old READY data.
        if self._dashboard_read is None or self._dashboard_read.done():
            self._dashboard_read = asyncio.create_task(
                asyncio.wait_for(self._reader.read(), timeout=timeout)
            )
            self._dashboard_read.add_done_callback(self._clear_dashboard_read)
        return await asyncio.shield(self._dashboard_read)

    def _clear_dashboard_read(self, task: asyncio.Task[GlobalMetadataDocument]) -> None:
        if self._dashboard_read is task:
            self._dashboard_read = None
        if not task.cancelled():
            task.exception()

    async def list_datasets(self) -> list[dict[str, Any]]:
        document = await self._reader.read()
        return [self._safe_dataset(item) for item in document.datasets]

    async def list_partitions(
        self, dataset: str, *, offset: int = 0, limit: int = 200
    ) -> dict[str, Any]:
        document = await self._reader.read()
        section = document.dataset(dataset)
        if section is None:
            raise ValueError(f"Unsupported dataset: {dataset!r}")
        selected = section.partitions[offset : offset + limit]
        return {
            "items": [self._safe_partition(section.name, item) for item in selected],
            "offset": offset,
            "limit": limit,
            "total": len(section.partitions),
        }

    async def list_partition_options(
        self,
        dataset: str,
        key: str,
        filters: dict[str, str],
        *,
        limit: int = 200,
    ) -> list[Any]:
        document = await self._reader.read()
        section = document.dataset(dataset)
        if section is None:
            raise ValueError(f"Unsupported dataset: {dataset!r}")
        definitions = {item.name: item for item in section.partitionKeys}
        if key not in definitions or not definitions[key].queryable:
            raise ValueError(f"Unsupported partition key: {key!r}")
        if not set(filters).issubset(definitions):
            raise ValueError("Partition filters contain unsupported keys")
        values = {
            item.values[key]
            for item in section.partitions
            if key in item.values
            and all(
                str(item.values.get(name)) == value for name, value in filters.items()
            )
        }
        return sorted(values, key=str)[:limit]

    @staticmethod
    def _safe_dataset(dataset: GlobalDatasetMetadata) -> dict[str, Any]:
        return {
            "name": dataset.name,
            "label": dataset.label,
            "partitionKeys": [
                {
                    "name": item.name,
                    "type": item.type.value,
                    "required": item.required,
                    "order": item.order,
                    "queryable": item.queryable,
                    "label": item.label,
                }
                for item in dataset.partitionKeys
            ],
            "partitionCount": len(dataset.partitions),
        }

    @staticmethod
    def _safe_partition(
        dataset: str, partition: GlobalPartitionMetadata
    ) -> dict[str, Any]:
        return {
            "dataset": dataset,
            "partition": partition.values,
            "status": partition.status,
            "dataVersion": partition.dataVersion,
            "schemaVersion": partition.schemaVersion,
            "schemaHash": partition.schemaHash,
            "objectCount": partition.objectCount,
            "totalBytes": partition.totalBytes,
            "rowCount": partition.rowCount,
            "columnCount": partition.columnCount,
            "columns": [vars(item) for item in partition.columns],
            "minTimestamp": partition.minTimestamp,
            "maxTimestamp": partition.maxTimestamp,
            "inputs": [vars(item) for item in partition.inputs],
            "generatedAt": partition.generatedAt,
            "sourceExecutionId": partition.sourceExecutionId,
        }


def build_metadata_services(
    registry: StorageProviderRegistry,
    settings: QueryServiceSettings,
) -> tuple[DatasetResolver, DatasetCatalogService]:
    from py_common.storage.output_readiness import metadata_reader
    from py_common.storage.parquet import ParquetStorage

    parquet = ParquetStorage(
        registry,
        StorageProvider.MINIO,
        settings.minio.bucket,
        snapshot_paths=settings.stock_data_paths,
    )
    reader = metadata_reader(settings)
    client = create_minio_client(settings.minio)

    def stat_version(path: str, version: str) -> str | None:
        return client.stat_object(
            settings.minio.bucket, path, version_id=version
        ).version_id

    return (
        DatasetResolver(reader, settings, parquet, stat_version),
        DatasetCatalogService(reader),
    )
