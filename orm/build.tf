variable "repository_ocid" {
  type    = string
  default = ""
}
variable "source_commit" {
  type    = string
  default = ""
  validation {
    condition     = var.source_commit == "" || can(regex("^[a-f0-9]{40}$", var.source_commit))
    error_message = "Use the full reviewed Git commit SHA."
  }
}
locals {
  build          = var.image == ""
  builds         = local.build ? { native = var.name } : {}
  registry_image = "ocir.${var.region}.oci.oraclecloud.com/${local.namespace}/${var.name}:${var.source_commit}"
  function_image = local.build ? local.registry_image : var.image
}
data "oci_devops_repository" "source" {
  for_each      = local.builds
  repository_id = var.repository_ocid
  lifecycle {
    precondition {
      condition     = var.repository_ocid != "" && var.source_commit != "" && var.shape == "GENERIC_X86"
      error_message = "Choose a native OCI repository, reviewed commit and GENERIC_X86, or specify an existing image."
    }
    postcondition {
      condition     = self.compartment_id == var.compartment_ocid
      error_message = "Use a dedicated source repository in the target compartment."
    }
  }
}
resource "oci_artifacts_container_repository" "images" {
  for_each       = local.builds
  compartment_id = var.compartment_ocid
  display_name   = var.name
  is_public      = false
}
resource "oci_logging_log_group" "build" {
  for_each       = local.builds
  compartment_id = var.compartment_ocid
  display_name   = "${var.name}-build"
}
resource "oci_logging_log" "build" {
  for_each     = local.builds
  display_name = "${var.name}-build"
  log_group_id = oci_logging_log_group.build[each.key].id
  log_type     = "SERVICE"
  is_enabled   = true
  configuration {
    compartment_id = var.compartment_ocid
    source {
      category    = "all"
      resource    = data.oci_devops_repository.source[each.key].project_id
      service     = "devops"
      source_type = "OCISERVICE"
    }
  }
}
resource "oci_devops_build_pipeline" "build" {
  for_each     = local.builds
  project_id   = data.oci_devops_repository.source[each.key].project_id
  display_name = var.name
}
resource "oci_identity_policy" "builder" {
  for_each       = local.builds
  compartment_id = var.compartment_ocid
  name           = "${var.name}-build"
  description    = "Read the dedicated build source and publish only to the private Function repository"
  statements = [
    "Allow any-user to read devops-repository in compartment id ${var.compartment_ocid} where all {request.principal.type='devopsbuildpipeline', request.principal.id='${oci_devops_build_pipeline.build[each.key].id}', target.repository.id='${var.repository_ocid}'}",
    "Allow any-user to read devops-deploy-artifact in compartment id ${var.compartment_ocid} where all {request.principal.type='devopsbuildpipeline', request.principal.id='${oci_devops_build_pipeline.build[each.key].id}'}",
    "Allow any-user to manage repos in compartment id ${var.compartment_ocid} where all {request.principal.type='devopsbuildpipeline', request.principal.id='${oci_devops_build_pipeline.build[each.key].id}', target.repo.name='${var.name}'}"
  ]
}
resource "oci_devops_build_pipeline_stage" "compile" {
  description               = "Build the reviewed Function source"
  for_each                  = local.builds
  build_pipeline_id         = oci_devops_build_pipeline.build[each.key].id
  display_name              = "Build and test"
  build_pipeline_stage_type = "BUILD"
  image                     = "OL8_X86_64_STANDARD_10"
  build_spec_file           = "build_spec.yaml"
  primary_build_source      = "source"
  build_source_collection {
    items {
      connection_type = "DEVOPS_CODE_REPOSITORY"
      repository_id   = var.repository_ocid
      repository_url  = data.oci_devops_repository.source[each.key].http_url
      branch          = trimprefix(data.oci_devops_repository.source[each.key].default_branch, "refs/heads/")
      name            = "source"
    }
  }
  build_pipeline_stage_predecessor_collection {
    items { id = oci_devops_build_pipeline.build[each.key].id }
  }
}
resource "oci_devops_deploy_artifact" "image" {
  for_each                   = local.builds
  project_id                 = data.oci_devops_repository.source[each.key].project_id
  display_name               = var.name
  deploy_artifact_type       = "DOCKER_IMAGE"
  argument_substitution_mode = "NONE"
  deploy_artifact_source {
    deploy_artifact_source_type = "OCIR"
    image_uri                   = local.registry_image
  }
  depends_on = [oci_artifacts_container_repository.images]
}
resource "oci_devops_build_pipeline_stage" "publish" {
  for_each                  = local.builds
  build_pipeline_id         = oci_devops_build_pipeline.build[each.key].id
  display_name              = "Publish image"
  build_pipeline_stage_type = "DELIVER_ARTIFACT"
  deliver_artifact_collection {
    items {
      artifact_id   = oci_devops_deploy_artifact.image[each.key].id
      artifact_name = "renderer"
    }
  }
  build_pipeline_stage_predecessor_collection {
    items { id = oci_devops_build_pipeline_stage.compile[each.key].id }
  }
}
resource "oci_devops_build_run" "build" {
  for_each          = local.builds
  build_pipeline_id = oci_devops_build_pipeline.build[each.key].id
  display_name      = "${var.name}-${substr(var.source_commit, 0, 8)}"
  commit_info {
    commit_hash       = var.source_commit
    repository_branch = trimprefix(data.oci_devops_repository.source[each.key].default_branch, "refs/heads/")
    repository_url    = data.oci_devops_repository.source[each.key].http_url
  }
  depends_on = [oci_logging_log.build, oci_identity_policy.builder, oci_devops_build_pipeline_stage.publish]

}
data "oci_artifacts_container_images" "built" {
  for_each       = local.builds
  compartment_id = var.compartment_ocid
  repository_id  = oci_artifacts_container_repository.images[each.key].id
  version        = var.source_commit
  depends_on     = [oci_devops_build_run.build]
}
output "deployed_image_digest" { value = oci_functions_function.renderer.image_digest }
data "oci_functions_application" "existing" {
  count          = local.build && var.application_ocid != "" ? 1 : 0
  application_id = var.application_ocid
  lifecycle {
    postcondition {
      condition     = self.shape == "GENERIC_X86" && self.compartment_id == var.compartment_ocid
      error_message = "The managed builder requires a GENERIC_X86 application in this compartment."
    }
  }
}
