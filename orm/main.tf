provider "oci" {
  region = var.region
}
data "oci_objectstorage_namespace" "current" {
  compartment_id = var.compartment_ocid
}
locals {
  namespace  = data.oci_objectstorage_namespace.current.namespace
  expression = "${var.metric_name}[${var.interval_minutes}m].sum()"
  query      = var.mql_override != "" ? var.mql_override : "${local.expression} > ${var.threshold}"
  bucket     = "${var.name}-${substr(sha256(var.compartment_ocid), 0, 10)}-state"
}
resource "oci_objectstorage_bucket" "state" {
  compartment_id = var.compartment_ocid
  namespace      = local.namespace
  name           = local.bucket
  access_type    = "NoPublicAccess"
  lifecycle { prevent_destroy = true }
}
resource "oci_ons_notification_topic" "alerts" {
  compartment_id = var.compartment_ocid
  name           = var.name
}
resource "oci_monitoring_alarm" "alerts" {
  compartment_id                                = var.compartment_ocid
  metric_compartment_id                         = var.compartment_ocid
  display_name                                  = var.name
  namespace                                     = var.metric_namespace
  query                                         = local.query
  destinations                                  = [oci_ons_notification_topic.alerts.topic_id]
  severity                                      = var.severity
  pending_duration                              = "PT1M"
  message_format                                = "RAW"
  is_notifications_per_metric_dimension_enabled = true
  is_enabled                                    = var.enable_alarm
}
resource "oci_functions_function" "renderer" {
  depends_on = [data.oci_functions_application.existing]
  lifecycle {
    precondition {
      condition = var.preview_only || alltrue([
        for address in [var.sender, var.recipient] :
        can(regex("^[^@,;<>[:space:]]+@[^@,;<>[:space:]]+[.][A-Za-z]{2,}$", address)) && !endswith(lower(address), ".invalid")
      ])
      error_message = "Use one explicit sender and recipient address before enabling delivery."
    }
    precondition {
      condition     = var.preview_only || local.build || can(regex("^sha256:[0-9a-f]{64}$", var.image_digest))
      error_message = "Live delivery with a prebuilt image requires its sha256 digest."
    }
  }
  application_id     = var.application_ocid != "" ? var.application_ocid : oci_functions_application.app[0].id
  display_name       = var.name
  image              = local.function_image
  image_digest       = local.build ? one(data.oci_artifacts_container_images.built["native"].container_image_collection[0].items).digest : (var.image_digest == "" ? null : var.image_digest)
  memory_in_mbs      = 512
  timeout_in_seconds = 60
  config = {
    PYTHONPATH         = "/function"
    ALARM_ID           = oci_monitoring_alarm.alerts.id
    FROM_EMAIL         = var.sender
    TO_EMAIL           = var.recipient
    SENDER_COMPARTMENT = var.sender_compartment_ocid == "" ? var.compartment_ocid : var.sender_compartment_ocid
    STATE_NAMESPACE    = local.namespace
    STATE_BUCKET       = oci_objectstorage_bucket.state.name
    PILOT_PREVIEW      = var.preview_only ? "1" : "0"
    TEAM_NAME          = var.team_name
    SUBJECT_PREFIX     = var.subject_prefix
    PLAYBOOK_TEXT      = var.playbook
    FIELD_ALIASES      = var.field_aliases
    MASK_IDENTITY      = var.mask_identity ? "1" : "0"
    MASK_RESOURCE_IDS  = var.mask_ids ? "1" : "0"
    LOG_EXPLORER_URL   = var.explorer_url
    COUNT_QUERY        = var.count_query
  }
}
resource "oci_ons_subscription" "function" {
  compartment_id = var.compartment_ocid
  protocol       = "ORACLE_FUNCTIONS"
  endpoint       = oci_functions_function.renderer.id
  topic_id       = oci_ons_notification_topic.alerts.topic_id
}
resource "oci_log_analytics_namespace_scheduled_task" "search" {
  count          = var.enable_schedule ? 1 : 0
  compartment_id = var.compartment_ocid
  display_name   = var.name
  namespace      = local.namespace
  kind           = "STANDARD"
  task_type      = "SAVED_SEARCH"
  action {
    type            = "STREAM"
    saved_search_id = var.saved_search_ocid
    metric_extraction {
      compartment_id = var.compartment_ocid
      namespace      = var.metric_namespace
      metric_name    = var.metric_name
    }
  }
  schedules {
    schedule {
      type               = "FIXED_FREQUENCY"
      recurring_interval = "PT${var.interval_minutes}M"
      query_offset_secs  = var.offset_seconds
      repeat_count       = var.repeat_count
      misfire_policy     = "RETRY_ONCE"
    }
  }
  lifecycle {
    precondition {
      condition     = length(trimspace(var.saved_search_ocid)) > 0
      error_message = "Set the Log Analytics saved search OCID before enabling the schedule."
    }
  }
  depends_on = [oci_ons_subscription.function]
}
output "function_id" { value = oci_functions_function.renderer.id }
output "alarm_id" { value = oci_monitoring_alarm.alerts.id }
output "task_id" { value = try(oci_log_analytics_namespace_scheduled_task.search[0].scheduled_task_id, null) }
output "state_bucket" { value = local.bucket }
resource "oci_functions_application" "app" {
  count                      = var.application_ocid == "" ? 1 : 0
  compartment_id             = var.compartment_ocid
  display_name               = var.name
  subnet_ids                 = [var.subnet_ocid]
  network_security_group_ids = var.nsg_ocid == "" ? [] : [var.nsg_ocid]
  shape                      = var.shape
  lifecycle {
    precondition {
      condition     = var.subnet_ocid != ""
      error_message = "Supply an existing application OCID or a subnet OCID for a new application."
    }
  }
}
variable "create_function_policy" {
  type    = bool
  default = true
}
resource "oci_identity_policy" "renderer" {
  count          = var.create_function_policy ? 1 : 0
  compartment_id = var.compartment_ocid
  name           = "${var.name}-renderer"
  description    = "Limit alert rendering to one function and its private state bucket"
  statements = concat([
    "Allow any-user to manage objects in compartment id ${var.compartment_ocid} where all {request.principal.type='fnfunc', request.principal.id='${oci_functions_function.renderer.id}', target.bucket.name='${local.bucket}', any {request.permission='OBJECT_READ', request.permission='OBJECT_CREATE', request.permission='OBJECT_OVERWRITE'}}",
    ], var.preview_only ? [] : [
    "Allow any-user to use email-family in compartment id ${var.compartment_ocid} where all {request.principal.type='fnfunc', request.principal.id='${oci_functions_function.renderer.id}'}"
  ])
  lifecycle {
    precondition {
      condition     = var.sender_compartment_ocid == "" || var.sender_compartment_ocid == var.compartment_ocid
      error_message = "For another sender compartment, leave create_function_policy off and configure both grants separately."
    }
  }
}
