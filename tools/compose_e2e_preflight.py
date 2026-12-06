"""Render and validate a fixture-only P5-I4 Compose model without starting it."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import uuid
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPOSE_FILES = (
    "docker-compose.yaml",
    "docker-compose.infra.yaml",
    "docker-compose.services.yaml",
)
APPS = {"platform", "analyzer", "ingestor", "query-service", "console"}
SERVICES = APPS | {"postgres", "minio", "minio-init", "kafka"}
VOLUMES = {"postgres_data", "minio_data", "kafka_data", "kafka_secrets"}
VOLUME_MOUNTS = {
    "postgres": {"/var/lib/postgresql/data": "postgres_data"},
    "minio": {"/data": "minio_data"},
    "kafka": {
        "/etc/kafka/secrets": "kafka_secrets",
        "/var/lib/kafka/data": "kafka_data",
    },
}
SOURCE_LABEL = "org.omni.fixture.source-sha256"
BUILD_INPUTS = (
    ".dockerignore",
    "package.json",
    "package-lock.json",
    "pyproject.toml",
    "uv.lock",
    "apps/core",
    "apps/omni-console",
    "configs/docker",
    "configs/shared",
    "database/migrations",
    "libs/py-common",
    *(
        f"apps/{app}/{name}"
        for app in ("analyzer", "ingestor", "query-service")
        for name in ("app", "main.py", "pyproject.toml")
    ),
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def run(
    args: list[str],
    env: dict[str, str],
    *,
    timeout: int = 45,
    input_text: str | None = None,
    merge_stderr: bool = False,
) -> str:
    result = subprocess.run(
        args,
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT if merge_stderr else subprocess.PIPE,
        text=True,
        timeout=timeout,
        input=input_text,
        check=False,
    )
    if result.returncode:
        # Compose is only invoked here against copies with synthetic settings.
        # Redact fixture tokens even from diagnostics for those copies.
        detail = re.sub(r"[a-f0-9]{32,}", "<redacted>", (result.stderr or "").strip())
        raise RuntimeError(
            f"{Path(args[0]).name} failed (exit {result.returncode}): {detail}"
        )
    return result.stdout.strip()


def clean_env() -> dict[str, str]:
    names = {
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "WINDIR",
        "COMSPEC",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "HOMEDRIVE",
        "HOMEPATH",
        "HOME",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMDATA",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "PROGRAMW6432",
    }
    return {key: val for key, val in os.environ.items() if key.upper() in names}


def fixture_source_digest(env: dict[str, str], snapshot: Path | None = None) -> str:
    listed = subprocess.check_output(
        [
            "git",
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            *BUILD_INPUTS,
        ],
        cwd=ROOT,
        env=env,
    )
    digest = hashlib.sha256()
    for name in sorted(set(listed.split(b"\0")) - {b""}):
        relative = Path(os.fsdecode(name))
        source = ROOT / relative
        if not source.exists():
            continue
        require(
            source.is_file() and not source.is_symlink(),
            f"unsupported build input: {relative}",
        )
        content = source.read_bytes()
        digest.update(name + b"\0" + hashlib.sha256(content).digest())
        if snapshot is not None:
            target = snapshot / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    return digest.hexdigest()


def build_fixture_images(docker: list[str], env: dict[str, str], prefix: str) -> str:
    with tempfile.TemporaryDirectory(
        prefix="build-", dir=ROOT / ".agent" / "compose-e2e"
    ) as folder:
        snapshot = Path(folder)
        digest = fixture_source_digest(env, snapshot)
        for app in sorted(APPS):
            dockerfile = {
                "platform": "apps/core/Dockerfile",
                "console": "apps/omni-console/Dockerfile",
            }.get(app, "configs/docker/python.Dockerfile")
            flags = []
            if dockerfile == "configs/docker/python.Dockerfile":
                project = "omni-query-service" if app == "query-service" else app
                flags = [
                    "--build-arg",
                    f"SERVICE={app}",
                    "--build-arg",
                    f"PROJECT={project}",
                ]
            print(f"Building fixture image: {app}", flush=True)
            run(
                [
                    *docker,
                    "build",
                    "--tag",
                    f"{prefix}-{app}",
                    "--file",
                    str(snapshot / dockerfile),
                    "--label",
                    f"{SOURCE_LABEL}={digest}",
                    *flags,
                    str(snapshot),
                ],
                env,
                timeout=900,
            )
        require(
            fixture_source_digest(env) == digest,
            "fixture sources changed during image build",
        )
        return digest


def write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def retained_snapshot(docker: list[str], env: dict[str, str]) -> dict:
    label = "label=com.docker.compose.project=omni"
    ids = run([*docker, "ps", "-aq", "--filter", label], env).splitlines()
    volumes = set(
        run([*docker, "volume", "ls", "-q", "--filter", label], env).splitlines()
    )
    networks = set(
        run([*docker, "network", "ls", "-q", "--filter", label], env).splitlines()
    )
    containers = {}
    for cid in sorted(ids):
        data = json.loads(run([*docker, "inspect", "--type", "container", cid], env))[0]
        mounts = data["Mounts"]
        attached = data["NetworkSettings"]["Networks"]
        volumes.update(m["Name"] for m in mounts if m["Type"] == "volume")
        networks.update(n["NetworkID"] or name for name, n in attached.items())
        containers[data["Id"]] = {
            "started_at": data["State"]["StartedAt"],
            "image_id": data["Image"],
            "volume_names": sorted(m["Name"] for m in mounts if m["Type"] == "volume"),
            "mount_destinations": sorted(m["Destination"] for m in mounts),
            "network_names": sorted(attached),
        }
    return {
        "containers": containers,
        "volumes": {
            name: run(
                [*docker, "volume", "inspect", "--format", "{{.CreatedAt}}", name], env
            )
            for name in sorted(volumes)
        },
        "networks": sorted(
            {
                run([*docker, "network", "inspect", "--format", "{{.Id}}", name], env)
                for name in networks
            }
        ),
    }


def isolated_model(
    model: dict, runtime: Path, project: str, settings: dict[str, str]
) -> dict:
    services = {name: model["services"][name] for name in SERVICES}
    for name, spec in services.items():
        for key in ("container_name", "ports", "env_file", "build"):
            spec.pop(key, None)
        spec.update(networks={"default": None}, restart="no", pull_policy="never")
        spec.setdefault("image", f"omni-{name}")
    # No host ingress: a future scenario can exercise HTTP from inside the network.
    services["query-service"]["volumes"] = [
        {
            "type": "bind",
            "source": (runtime / "sqlite").as_posix(),
            "target": "/var/lib/omni-query",
            "bind": {"create_host_path": False},
        }
    ]
    services["postgres"]["environment"].update(
        POSTGRES_DB=settings["POSTGRES_DB"],
        POSTGRES_USER=settings["POSTGRES_USER"],
        POSTGRES_PASSWORD=settings["POSTGRES_PASSWORD"],
    )
    services["minio"]["environment"].update(
        MINIO_ROOT_USER=settings["MINIO_ACCESS_KEY"],
        MINIO_ROOT_PASSWORD=settings["MINIO_SECRET_KEY"],
    )
    services["minio-init"]["environment"].update(
        AWS_ACCESS_KEY_ID=settings["MINIO_ACCESS_KEY"],
        AWS_SECRET_ACCESS_KEY=settings["MINIO_SECRET_KEY"],
    )
    kafka = services["kafka"]
    kafka["environment"].update(
        CLUSTER_ID=base64.urlsafe_b64encode(uuid.uuid4().bytes).decode().rstrip("="),
        KAFKA_METADATA_LOG_DIR="/var/lib/kafka/data",
        KAFKA_LOG_DIRS="/var/lib/kafka/data",
        KAFKA_ADVERTISED_LISTENERS="PLAINTEXT://kafka:29092",
        KAFKA_LISTENER_SECURITY_PROTOCOL_MAP="CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT",
        KAFKA_LISTENERS="PLAINTEXT://0.0.0.0:29092,CONTROLLER://0.0.0.0:29093",
    )
    kafka["volumes"] = [
        {"type": "volume", "source": source, "target": target}
        for target, source in VOLUME_MOUNTS["kafka"].items()
    ]
    services["postgres"]["healthcheck"]["test"] = [
        "CMD",
        "pg_isready",
        "-U",
        settings["POSTGRES_USER"],
        "-d",
        settings["POSTGRES_DB"],
    ]
    kafka["healthcheck"] = {
        "test": ["CMD", "kafka-topics", "--bootstrap-server", "kafka:29092", "--list"],
        "interval": "5s",
        "timeout": "5s",
        "retries": 24,
    }
    return {
        "name": project,
        "services": services,
        "networks": {"default": {"name": f"{project}_default", "internal": True}},
        "volumes": {
            name: {"name": f"{project}_{name}", "driver": "local"} for name in VOLUMES
        },
    }


def fixture_binds(
    runtime: Path, name: str, fixture: bool
) -> dict[str, tuple[Path, bool]]:
    if name == "query-service":
        return {"/var/lib/omni-query": (runtime / "sqlite", True)}
    if name == "ingestor" and fixture:
        return {
            "/omni-fixture-provider": (runtime / "provider", False),
            "/omni-fixture-control": (runtime / "control", True),
        }
    return {}


def add_fixture(
    model: dict, runtime: Path, fixture_date: str, image_prefix: str
) -> None:
    provider_dir = runtime / "provider"
    provider_dir.mkdir()
    (runtime / "control").mkdir()
    shutil.copyfile(
        ROOT / "tools/compose_e2e_fixture_provider.py",
        provider_dir / "fixture_provider.py",
    )
    integration_dir = provider_dir / "tests" / "integration"
    integration_dir.mkdir(parents=True)
    shutil.copyfile(
        ROOT / "apps/ingestor/tests/integration/p14_worker.py",
        integration_dir / "p14_worker.py",
    )
    for name in APPS:
        model["services"][name]["image"] = f"{image_prefix}-{name}"
    platform = model["services"]["platform"]
    for key in (
        "APP_SCHEDULER_BACKFILL_ENABLED",
        "APP_OUTPUT_REGISTRATION_SHADOW_ENABLED",
        "APP_OUTPUT_REGISTRATION_ENROLLMENT_ENABLED",
        "APP_OUTPUT_REGISTRATION_READY_PROMOTION_ENABLED",
        "APP_OUTPUT_REGISTRATION_VERSIONED_STORAGE_ENABLED",
        "APP_OUTPUT_REGISTRATION_READER_ENABLED",
    ):
        platform["environment"][key] = "true"
    ingestor = model["services"]["ingestor"]
    ingestor["environment"].update(
        OMNI_COMPOSE_E2E="true",
        OMNI_FIXTURE_DATE=fixture_date,
        PYTHONPATH="/workspace/apps/ingestor",
    )
    ingestor["command"] = [
        "uvicorn",
        "fixture_provider:create_app",
        "--factory",
        "--app-dir",
        "/omni-fixture-provider",
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
    ]
    ingestor["volumes"] = [
        {
            "type": "bind",
            "source": source.as_posix(),
            "target": target,
            "read_only": not writable,
            "bind": {"create_host_path": False},
        }
        for target, (source, writable) in fixture_binds(
            runtime, "ingestor", True
        ).items()
    ]


def validate(
    model: dict, expected: dict, runtime: Path, project: str, *, fixture: bool = False
) -> None:
    require(
        model["name"] == project and set(model["services"]) == SERVICES,
        "project/service mismatch",
    )
    network = model["networks"].get("default", {})
    require(
        set(model["networks"]) == {"default"}
        and network.get("internal") is True
        and network.get("name") == f"{project}_default"
        and not network.get("external"),
        "external or unowned network",
    )
    require(set(model["volumes"]) == VOLUMES, "unexpected volume set")
    for key, volume in model["volumes"].items():
        require(
            volume.get("name") == f"{project}_{key}"
            and volume.get("driver") == "local"
            and not volume.get("external")
            and not volume.get("driver_opts"),
            "external or unowned volume",
        )
    forbidden = {
        "container_name",
        "ports",
        "env_file",
        "build",
        "network_mode",
        "extra_hosts",
        "privileged",
        "devices",
        "volumes_from",
        "pid",
        "ipc",
        "secrets",
        "configs",
        "cap_add",
        "dns",
    }
    target_volumes = {
        name: {("volume", source, target) for target, source in mounts.items()}
        for name, mounts in VOLUME_MOUNTS.items()
    }
    for name in SERVICES:
        target_volumes.setdefault(name, set()).update(
            ("bind", source.as_posix(), target)
            for target, (source, _) in fixture_binds(runtime, name, fixture).items()
        )
    for name, service in model["services"].items():
        require(not forbidden.intersection(service), f"inherited settings: {name}")
        require(set(service["networks"]) == {"default"}, f"unowned network: {name}")
        require(
            service.get("environment", {})
            == expected["services"][name].get("environment", {}),
            f"effective environment differs: {name}",
        )
        mounts = [
            (m["type"], m["source"], m["target"]) for m in service.get("volumes", [])
        ]
        require(
            len(mounts) == len(set(mounts))
            and set(mounts) == target_volumes.get(name, set()),
            f"unexpected mounts: {name}",
        )
        require(
            service.get("pull_policy") == "never", f"unpinned pull behavior: {name}"
        )
    platform = model["services"]["platform"]["environment"]
    require(
        platform["APP_SEED_JOB_DEFINITIONS_ENABLED"] == "false",
        "stock seeder enables schedules",
    )
    for name in ("KAFKA_BOOTSTRAP_SERVERS", "SPRING_KAFKA_BOOTSTRAP_SERVERS"):
        require(
            platform.get(name) == "kafka:29092",
            f"missing isolated Platform Kafka binding: {name}",
        )
    require(
        platform["SPRING_FLYWAY_ENABLED"] == "true"
        and platform["SPRING_DATASOURCE_URL"]
        == "jdbc:postgresql://postgres:5432/omni_fixture",
        "non-fixture Flyway target",
    )
    endpoints = {
        "KAFKA_BOOTSTRAP_SERVERS": "kafka:29092",
        "S3_ENDPOINT_URL": "http://minio:9000",
        "MINIO_ENDPOINT": "http://minio:9000",
        "OUTPUT_READINESS_API_URL": "http://platform:8080/api/v1/jobs/output-readiness",
        "SPRING_KAFKA_BOOTSTRAP_SERVERS": "kafka:29092",
        "ANALYZER_BASE_URL": "http://analyzer:8000",
    }
    for name in APPS:
        for key, value in model["services"][name]["environment"].items():
            if key in endpoints:
                require(value == endpoints[key], f"invalid endpoint: {name}/{key}")
            elif key == "DATABASE_URL":
                require(
                    bool(
                        re.fullmatch(
                            r"postgresql\+asyncpg://fixture:[a-f0-9]+@postgres:5432/omni_fixture",
                            value,
                        )
                    ),
                    "invalid Analyzer database endpoint",
                )
            else:
                require(
                    not any(
                        marker in value
                        for marker in ("://", "docker.sock", "host.docker.internal")
                    )
                    or key == "SPRING_DATASOURCE_URL",
                    f"unexpected endpoint: {name}/{key}",
                )


def inspect_owned(docker: list[str], env: dict[str, str], project: str) -> dict:
    """Read all labeled resources; reject unexpected resources before using them."""
    require(
        bool(re.fullmatch(r"omni-p5-i4-e2e-[0-9a-f]{12}", project)),
        "invalid project scope",
    )
    selector = f"label=com.docker.compose.project={project}"
    result: dict = {}
    for kind, listing in (
        ("container", ["ps", "-aq"]),
        ("network", ["network", "ls", "-q"]),
        ("volume", ["volume", "ls", "-q"]),
    ):
        items = result[kind] = {}
        ids = run([*docker, *listing, "--filter", selector], env).splitlines()
        for resource_id in ids:
            rows = json.loads(
                run([*docker, "inspect", "--type", kind, resource_id], env)
            )
            require(len(rows) == 1, f"ambiguous {kind} identity")
            resource = rows[0]
            labels = (
                resource["Config"]["Labels"]
                if kind == "container"
                else resource["Labels"]
            )
            require(
                labels.get("com.docker.compose.project") == project, f"unowned {kind}"
            )
            if kind == "container":
                key = labels.get("com.docker.compose.service")
                require(
                    key in SERVICES and resource["Name"] == f"/{project}-{key}-1",
                    "unexpected container",
                )
                require(
                    labels.get("com.docker.compose.oneoff", "").lower() == "false",
                    "unexpected one-off container",
                )
            elif kind == "network":
                key = labels.get("com.docker.compose.network")
                require(
                    key == "default" and resource["Name"] == f"{project}_default",
                    "unexpected network",
                )
            else:
                key = labels.get("com.docker.compose.volume")
                require(
                    key in VOLUMES and resource["Name"] == f"{project}_{key}",
                    "unexpected volume",
                )
            require(key not in items, f"duplicate {kind} identity")
            items[key] = resource
    return result


def assert_vacant(docker: list[str], env: dict[str, str], project: str) -> None:
    require(
        not any(inspect_owned(docker, env, project).values()), "project already exists"
    )
    for command, names in (
        (
            ["ps", "-a", "--format", "{{.Names}}"],
            {f"{project}-{name}-1" for name in SERVICES},
        ),
        (["network", "ls", "--format", "{{.Name}}"], {f"{project}_default"}),
        (
            ["volume", "ls", "--format", "{{.Name}}"],
            {f"{project}_{name}" for name in VOLUMES},
        ),
    ):
        require(
            not names.intersection(run([*docker, *command], env).splitlines()),
            "daemon name collision",
        )


def validate_created(
    resources: dict, runtime: Path, images: dict, model: dict, *, fixture: bool = False
) -> None:
    containers, networks, volumes = (
        resources[kind] for kind in ("container", "network", "volume")
    )
    require(
        set(containers) == SERVICES
        and set(volumes) == VOLUMES
        and set(networks) == {"default"},
        "runtime resource set mismatch",
    )
    network = networks["default"]
    require(
        network["Internal"]
        and not network["Ingress"]
        and network["Driver"] == "bridge",
        "unsafe daemon network",
    )
    for volume in volumes.values():
        require(
            volume["Driver"] == "local" and not volume["Options"],
            "unsafe daemon volume",
        )
    for name, data in containers.items():
        require(data["Image"] == images[name], f"image changed: {name}")
        require(
            data["State"]["Status"] == "created",
            f"container started before inspection: {name}",
        )
        host = data["HostConfig"]
        require(
            host["NetworkMode"] == network["Name"]
            and not host["PortBindings"]
            and not host["PublishAllPorts"],
            f"unsafe network configuration: {name}",
        )
        require(
            not (
                host["Privileged"]
                or host["Devices"]
                or host["DeviceRequests"]
                or host["CapAdd"]
                or host["ExtraHosts"]
                or host["Dns"]
                or host["VolumesFrom"]
                or host["PidMode"] == "host"
                or host["IpcMode"] == "host"
            ),
            f"unsafe host configuration: {name}",
        )
        require(
            host["RestartPolicy"]["Name"] == "no", f"unexpected restart policy: {name}"
        )
        attached = data["NetworkSettings"]["Networks"] or {}
        require(
            set(attached).issubset({network["Name"]}),
            f"unexpected attached network: {name}",
        )
        env = dict(item.split("=", 1) for item in data["Config"]["Env"])
        require(
            all(
                env.get(k) == v
                for k, v in model["services"][name].get("environment", {}).items()
            ),
            f"daemon environment mismatch: {name}",
        )
        require(
            not set(env).intersection(
                {
                    "HTTP_PROXY",
                    "HTTPS_PROXY",
                    "ALL_PROXY",
                    "http_proxy",
                    "https_proxy",
                    "all_proxy",
                    "DOCKER_HOST",
                    "AWS_SESSION_TOKEN",
                }
            ),
            f"unexpected injected environment: {name}",
        )
        expected_volumes = VOLUME_MOUNTS.get(name, {})
        binds = fixture_binds(runtime, name, fixture)
        expected_targets = set(expected_volumes) | set(binds)
        mounts = {mount["Destination"]: mount for mount in data["Mounts"]}
        require(
            set(mounts) == expected_targets and len(mounts) == len(data["Mounts"]),
            f"unexpected daemon mounts: {name}",
        )
        for target, key in expected_volumes.items():
            mount = mounts[target]
            require(
                mount["Type"] == "volume"
                and mount["Name"] == volumes[key]["Name"]
                and mount["RW"],
                f"unowned daemon volume: {name}",
            )
        for target, (host_path, writable) in binds.items():
            mount = mounts[target]
            source = host_path.resolve().as_posix()
            candidates = {source}
            if re.match(r"^[A-Za-z]:/", source):
                candidates.add(f"/run/desktop/mnt/host/{source[0].lower()}{source[2:]}")
            require(
                mount["Type"] == "bind"
                and mount["RW"] is writable
                and mount["Source"] in candidates,
                f"unexpected local bind: {name}/{target}",
            )


def remove_owned(
    docker: list[str], env: dict[str, str], project: str, started_ids: set[str]
) -> None:
    owned = inspect_owned(docker, env, project)
    for data in owned["container"].values():
        if data["State"]["Status"] != "created":
            require(
                data["Id"] in started_ids, "cleanup refuses unknown started containers"
            )
            if data["State"]["Running"]:
                run([*docker, "stop", "--time", "15", data["Id"]], env)
    for kind, cmd, id_field in (
        ("container", ["container", "rm"], "Id"),
        ("network", ["network", "rm"], "Id"),
        ("volume", ["volume", "rm"], "Name"),
    ):
        for data in owned[kind].values():
            run([*docker, *cmd, data[id_field]], env)
    assert_vacant(docker, env, project)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--verify-created",
        action="store_true",
        help="inspect and remove stopped fixture containers; never start them",
    )
    mode.add_argument(
        "--run-fixture",
        action="store_true",
        help="start and exercise only the validated fixture project",
    )
    parser.add_argument(
        "--build-fixture",
        action="store_true",
        help="build application images from a fingerprinted source snapshot",
    )
    parser.add_argument("--fixture-date", type=date.fromisoformat)
    parser.add_argument("--image-prefix")
    args = parser.parse_args()
    fixture = args.fixture_date is not None
    if (args.run_fixture or args.build_fixture) and not fixture:
        parser.error(
            "fixture date and image prefix are required to build or run fixture images"
        )
    if fixture != bool(args.image_prefix):
        parser.error("fixture date and image prefix must be supplied together")
    if fixture and args.fixture_date.weekday() >= 5:
        parser.error("fixture date must be a weekday")
    if fixture and not re.fullmatch(
        r"omni-p5-i4-e2e-build-[0-9a-f]{12}", args.image_prefix
    ):
        parser.error("unapproved test image prefix")
    return args


def main() -> None:
    args = parse_args()
    fixture = args.fixture_date is not None
    env = clean_env()
    docker_exe = shutil.which("docker", path=env.get("PATH"))
    require(bool(docker_exe), "Docker CLI unavailable")
    context = run([docker_exe, "context", "show"], env)
    endpoint = run(
        [
            docker_exe,
            "context",
            "inspect",
            context,
            "--format",
            "{{.Endpoints.docker.Host}}",
        ],
        env,
    )
    require(endpoint.startswith(("npipe://", "unix://")), "Docker context is not local")
    docker = [docker_exe, "--context", context]
    revision = run(["git", "rev-parse", "HEAD"], env)
    dirty = run(["git", "status", "--porcelain"], env).splitlines()
    project = f"omni-p5-i4-e2e-{uuid.uuid4().hex[:12]}"
    runtime = ROOT / ".agent" / "compose-e2e" / project
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", str(runtime)], cwd=ROOT, env=env, check=False
    )
    require(ignored.returncode == 0, "fixture directory is not ignored")
    runtime.mkdir(parents=True, exist_ok=False)
    source_digest = None
    if fixture:
        source_digest = (
            build_fixture_images(docker, env, args.image_prefix)
            if args.build_fixture
            else fixture_source_digest(env)
        )
    (runtime / "sqlite").mkdir()
    for filename in COMPOSE_FILES:
        shutil.copyfile(ROOT / filename, runtime / filename)
    settings = {
        "APP_ENV": "development",
        "OMNI_FLYWAY_ENABLED": "true",
        "OMNI_SEED_JOBS": "false",
        "POSTGRES_DB": "omni_fixture",
        "POSTGRES_USER": "fixture",
        "POSTGRES_PASSWORD": secrets.token_hex(24),
        "MINIO_ACCESS_KEY": "omni-fixture",
        "MINIO_SECRET_KEY": secrets.token_hex(24),
        "OUTPUT_READINESS_API_TOKEN": secrets.token_hex(32),
    }
    # Compose includes have their own project-level interpolation environment.
    # Only this dedicated directory is used as the copied project's root.
    env_file = runtime / ".env"
    env_file.write_text(
        "".join(f"{k}={v}\n" for k, v in settings.items()), encoding="utf-8"
    )
    compose = [*docker, "compose", "--env-file", str(env_file), "-p", project]
    before = retained_snapshot(docker, env)
    write_json(runtime / "retained-before.json", before)
    canonical = json.loads(
        run(
            [
                *compose,
                "-f",
                str(runtime / COMPOSE_FILES[0]),
                "config",
                "--no-env-resolution",
                "--no-consistency",
                "--format",
                "json",
            ],
            env,
        )
    )
    expected = isolated_model(canonical, runtime, project, settings)
    if fixture:
        add_fixture(expected, runtime, args.fixture_date.isoformat(), args.image_prefix)
    effective_file = runtime / "isolated.compose.json"
    write_json(effective_file, expected)
    model = json.loads(
        run([*compose, "-f", str(effective_file), "config", "--format", "json"], env)
    )
    validate(model, expected, runtime, project, fixture=fixture)
    images = {}
    for name, spec in sorted(model["services"].items()):
        image = json.loads(run([*docker, "image", "inspect", spec["image"]], env))[0]
        images[name] = image["Id"]
        mounted = {m["target"] for m in spec.get("volumes", [])}
        require(
            set(image["Config"].get("Volumes") or {}).issubset(mounted),
            f"implicit image volumes: {name}",
        )
        if fixture and name in APPS:
            require(
                (image["Config"].get("Labels") or {}).get(SOURCE_LABEL)
                == source_digest,
                f"stale fixture image: {name}; rebuild with --build-fixture",
            )
    write_json(
        runtime / "ownership.json",
        {
            "project": project,
            "docker_context": context,
            "services": sorted(SERVICES),
            "network": f"{project}_default",
            "volumes": sorted(f"{project}_{name}" for name in VOLUMES),
            "bind_destinations": {"query-service": "/var/lib/omni-query"},
            "started": False,
        },
    )
    after = retained_snapshot(docker, env)
    write_json(runtime / "retained-after-preflight.json", after)
    require(before == after, "retained resources changed during preflight")
    write_json(
        runtime / "preflight.json",
        {
            "project": project,
            "revision": revision,
            "dirty": dirty,
            "context": context,
            "compose_version": run([*docker, "compose", "version", "--short"], env),
            "images": images,
            "fixture_source_sha256": source_digest,
            "model_sha256": hashlib.sha256(effective_file.read_bytes()).hexdigest(),
            "retained_identity_match": True,
            "containers_started": False,
        },
    )
    if args.verify_created or args.run_fixture:
        print(
            f"Inspecting stopped resources for {runtime.relative_to(ROOT)}", flush=True
        )
        assert_vacant(docker, env, project)
        started_ids: set[str] = set()
        try:
            run(
                [
                    *compose,
                    "-f",
                    str(effective_file),
                    "create",
                    "--no-build",
                    "--pull",
                    "never",
                ],
                env,
                timeout=120,
            )
            resources = inspect_owned(docker, env, project)
            validate_created(resources, runtime, images, model, fixture=fixture)
            write_json(
                runtime / "created.json",
                {
                    "containers": {
                        name: data["Id"]
                        for name, data in resources["container"].items()
                    },
                    "network": resources["network"]["default"]["Id"],
                    "volumes": sorted(
                        data["Name"] for data in resources["volume"].values()
                    ),
                    "containers_started": False,
                },
            )
            if args.run_fixture:
                from compose_e2e_runtime import exercise

                exercise(
                    docker,
                    env,
                    project,
                    runtime,
                    resources,
                    started_ids,
                    args.fixture_date,
                )
        finally:
            try:
                remove_owned(docker, env, project, started_ids)
            finally:
                after_cleanup = retained_snapshot(docker, env)
                write_json(runtime / "retained-after-create.json", after_cleanup)
                require(
                    before == after_cleanup,
                    "retained identities differ after create-only inspection",
                )
        print(
            f"Removed owned fixture resources: {runtime.relative_to(ROOT)}; started {len(started_ids)} containers"
        )
    else:
        print(
            f"Validated static isolation: {runtime.relative_to(ROOT)}; no containers started"
        )


if __name__ == "__main__":
    main()
