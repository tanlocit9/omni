const fs = require('node:fs');
const path = require('node:path');

const repositoryRoot = path.resolve(__dirname, '..');
const expectedArtifacts = [
  'libs/contracts/gen/java/com/omni/contracts/common/v1/DatasetRef.java',
  'libs/contracts/gen/java/com/omni/contracts/common/v1/DatasetOutput.java',
  'libs/contracts/gen/java/com/omni/contracts/common/v1/ExecutionStatus.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/JobCommand.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/JobStatusEvent.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/OutputRegistrationEvent.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/WorkerCompletionEvent.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/WorkerCompletionStatus.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/RegisteredWorkScope.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/ReviewedListingBatch.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/NormalizedListingBatch.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/ListingSyncCommand.java',
  'libs/contracts/gen/java/com/omni/contracts/job/v1/ListingSyncCompletion.java',
  'libs/contracts/gen/python/omni/contracts/common/v1/dataset_pb2.py',
  'libs/contracts/gen/python/omni/contracts/common/v1/execution_pb2.py',
  'libs/contracts/gen/python/omni/contracts/job/v1/job_command_pb2.py',
  'libs/contracts/gen/python/omni/contracts/job/v1/job_status_pb2.py',
  'libs/contracts/gen/python/omni/contracts/job/v1/output_registration_pb2.py',
  'libs/contracts/gen/python/omni/contracts/job/v1/reviewed_listing_batch_pb2.py',
];

const missing = expectedArtifacts.filter(
  (artifact) => !fs.existsSync(path.join(repositoryRoot, artifact))
);
if (missing.length > 0) {
  process.stderr.write(
    `Missing generated contract artifacts:\n${missing.join('\n')}\n`
  );
  process.exit(1);
}

console.log(
  `Verified ${expectedArtifacts.length} generated Java/Python contract artifacts.`
);
