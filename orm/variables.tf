variable "region" {
  type = string
}
variable "compartment_ocid" {
  type = string
}
variable "name" {
  type    = string
  default = "soc-alert"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,36}$", var.name))
    error_message = "Invalid name value."
  }
}
variable "application_ocid" {
  type    = string
  default = ""
}
variable "subnet_ocid" {
  type    = string
  default = ""
}
variable "nsg_ocid" {
  type    = string
  default = ""
}
variable "shape" {
  type    = string
  default = "GENERIC_X86"
}
variable "image" {
  default = ""
  type    = string
}
variable "image_digest" {
  type    = string
  default = ""
}
variable "sender" {
  default = "alerts@example.invalid"
  type    = string
}
variable "recipient" {
  default = "analyst@example.invalid"
  type    = string
}
variable "sender_compartment_ocid" {
  type    = string
  default = ""
}
variable "preview_only" {
  type    = bool
  default = true
}
variable "mask_ids" {
  type    = bool
  default = true
}
variable "team_name" {
  type    = string
  default = "SOC"
}
variable "subject_prefix" {
  type    = string
  default = "OCI Monitoring"
}
variable "playbook" {
  type    = string
  default = ""
}
variable "field_aliases" {
  type    = string
  default = "{}"
  validation {
    condition     = can(keys(jsondecode(var.field_aliases)))
    error_message = "Invalid field_aliases value."
  }
}
variable "explorer_url" {
  type    = string
  default = ""
}
variable "count_query" {
  type    = string
  default = ""
}
variable "metric_namespace" {
  type    = string
  default = "soc_alerts"
}
variable "metric_name" {
  type    = string
  default = "AdminChanges"
}
variable "interval_minutes" {
  type    = number
  default = 5
  validation {
    condition     = var.interval_minutes >= 5 && var.interval_minutes <= 60 && floor(var.interval_minutes) == var.interval_minutes
    error_message = "Invalid interval_minutes value."
  }
}
variable "threshold" {
  type    = number
  default = 0
}
variable "mql_override" {
  type    = string
  default = ""
}
variable "severity" {
  type    = string
  default = "INFO"
}
variable "enable_alarm" {
  type    = bool
  default = false
}
variable "saved_search_ocid" {
  type    = string
  default = ""
}
variable "enable_schedule" {
  type    = bool
  default = false
}
variable "offset_seconds" {
  type    = number
  default = 60
  validation {
    condition     = var.offset_seconds >= 0
    error_message = "Invalid offset_seconds value."
  }
}
variable "repeat_count" {
  type    = number
  default = 0
  validation {
    condition     = var.repeat_count >= -1 && floor(var.repeat_count) == var.repeat_count
    error_message = "Invalid repeat_count value."
  }
}
variable "mask_identity" {
  type    = bool
  default = true
}
