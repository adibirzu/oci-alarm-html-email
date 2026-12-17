# IAM for HTML alert delivery

Use a dedicated nonproduction compartment. Replace placeholders privately. The operator needs rights to create Resource Manager stacks and jobs, inspect the target compartment, read the source repository and namespace, use the chosen network, and provision the resources shown by Plan. Creating policies requires an authorized IAM operator. Do not assign administrator privileges to the build or the Function.

## What Apply creates

The managed build uses a dedicated OCI DevOps repository in a dedicated project. Only a trusted maintainer should be able to change its code or run its pipeline. The selected commit controls the commands that execute under the build identity. The builder policy in build.tf grants the exact pipeline read access to that repository and registry access restricted by target.repo.name. The exact builder can read DevOps deployment artifact definitions in this compartment. Use a dedicated compartment. The OCIR repository is private with commit-based tags and a digest-pinned Function.

The renderer policy in main.tf restricts object read, create and overwrite to the generated bucket and exact Function principal. Preview omits the email grant. Delivery adds use email-family in the sender compartment. Use a dedicated compartment and review this broader permission before enabling mail. For a separately managed sender or existing policy, disable create_function_policy and have an administrator apply the corresponding grants.

```text
Allow any-user to read devops-repository in compartment id <COMPARTMENT> where all {request.principal.type='devopsbuildpipeline', request.principal.id='<PIPELINE>', target.repository.id='<SOURCE_REPOSITORY>'}
Allow any-user to read devops-deploy-artifact in compartment id <COMPARTMENT> where all {request.principal.type='devopsbuildpipeline', request.principal.id='<PIPELINE>'}
Allow any-user to manage repos in compartment id <COMPARTMENT> where all {request.principal.type='devopsbuildpipeline', request.principal.id='<PIPELINE>', target.repo.name='<IMAGE_REPOSITORY_NAME>'}
Allow any-user to manage objects in compartment id <COMPARTMENT> where all {request.principal.type='fnfunc', request.principal.id='<FUNCTION>', target.bucket.name='<STATE_BUCKET>', any {request.permission='OBJECT_READ', request.permission='OBJECT_CREATE', request.permission='OBJECT_OVERWRITE'}}
Allow any-user to use email-family in compartment id <SENDER_COMPARTMENT> where all {request.principal.type='fnfunc', request.principal.id='<FUNCTION>'}
```

## Optional Log Analytics scheduling

The stack does not create tenancy policies. Start with a saved search restricted to the approved log group. Check IAM propagation before the first run. For an existing task use the exact task ID, even when broader compartment policies already exist.

```text
Allow any-user to read management-saved-search in compartment id <SEARCH_COMPARTMENT> where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>'}
Allow any-user to read loganalytics-log-group in compartment id <LOG_COMPARTMENT> where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>'}
Allow any-user to {LOG_ANALYTICS_QUERY_VIEW, LOG_ANALYTICS_QUERYJOB_WORK_REQUEST_READ, LOG_ANALYTICS_LOOKUP_READ} in compartment id <LOG_COMPARTMENT> where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>'}
Allow any-user to use metrics in compartment id <METRIC_COMPARTMENT> where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>', target.metrics.namespace='<NAMESPACE>'}
```

A new task may require permission to read the saved search during creation, before its OCID exists. Have the administrator review existing grants and restrict the bootstrap to a dedicated compartment. The pilot used request.principal.compartment.id for this step, which can include future tasks in that compartment.

If Audit confirms the task needs tenancy-level query execution, ask the tenancy administrator to review these two additional statements. Keep access to log groups compartment-scoped. A query returning 404 alone does not establish that the following grants are required.

```text
Allow any-user to {LOG_ANALYTICS_QUERY_VIEW, LOG_ANALYTICS_QUERYJOB_WORK_REQUEST_READ, LOG_ANALYTICS_LOOKUP_READ} in tenancy where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>'}
Allow any-user to read compartments in tenancy where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='<TASK>'}
```

Revoke external grants when retiring the task. Restrict publish permissions on the notification topic. Treat previews, logs, state files, addresses and all stack variables as private. Never pass a Git token or OCI signing key as a stack variable.
