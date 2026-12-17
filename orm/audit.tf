variable "continuous_audit" {
  type    = bool
  default = false
}
variable "audit_group_id" {
  type    = string
  default = ""
}
variable "tenancy_ocid" {
  type    = string
  default = ""
}
resource "oci_sch_service_connector" "audit" {
  count          = var.continuous_audit ? 1 : 0
  compartment_id = var.compartment_ocid
  display_name   = "${var.name}-audit"
  source {
    kind = "logging"
    log_sources {
      compartment_id = var.compartment_ocid
      log_group_id   = "_Audit"
    }
  }
  tasks {
    kind      = "logRule"
    condition = "data.eventName = 'UpdatePolicy' and data.resourceId = '${oci_identity_policy.renderer[0].id}'"
  }
  target {
    kind         = "loggingAnalytics"
    log_group_id = var.audit_group_id
  }
  lifecycle {
    precondition {
      condition     = var.create_function_policy && var.enable_schedule && var.repeat_count == -1 && var.audit_group_id != "" && var.tenancy_ocid != ""
      error_message = "Continuous Audit needs a renderer policy, recurring task, tenancy and destination group."
    }
  }
}
resource "oci_identity_policy" "audit" {
  count          = var.continuous_audit ? 1 : 0
  compartment_id = var.compartment_ocid
  name           = "${var.name}-audit"
  description    = "Read compartment Audit and upload to the selected Log Analytics group"
  statements = [
    "Allow any-user to read audit-events in compartment id ${var.compartment_ocid} where all {request.principal.type='serviceconnector', request.principal.id='${oci_sch_service_connector.audit[0].id}'}",
    "Allow any-user to {LOG_ANALYTICS_LOG_GROUP_UPLOAD_LOGS} in compartment id ${var.compartment_ocid} where all {request.principal.type='serviceconnector', request.principal.id='${oci_sch_service_connector.audit[0].id}', target.loganalytics-log-group.id='${var.audit_group_id}'}"
  ]
}
resource "oci_identity_policy" "query" {
  count          = var.continuous_audit ? 1 : 0
  compartment_id = var.tenancy_ocid
  name           = "${var.name}-query"
  description    = "Query execution and metadata for this scheduled search only"
  statements = [for verb in ["{LOG_ANALYTICS_QUERY_VIEW, LOG_ANALYTICS_QUERYJOB_WORK_REQUEST_READ, LOG_ANALYTICS_LOOKUP_READ}", "read compartments"] :
    "Allow any-user to ${verb} in tenancy where all {request.principal.type='loganalyticsscheduledtask', request.principal.id='${oci_log_analytics_namespace_scheduled_task.search[0].scheduled_task_id}'}"
  ]
}
