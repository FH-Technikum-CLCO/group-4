data "azurerm_client_config" "current" {}

locals {
  # Stable, globally unique names without adding another Terraform provider.
  suffix         = substr(sha256("${data.azurerm_client_config.current.subscription_id}-${var.prefix}"), 0, 12)
  website_origin = trimsuffix(azurerm_storage_account.shortlink.primary_web_endpoint, "/")
  api_base       = "https://${azurerm_function_app_flex_consumption.shortlink.default_hostname}/api"
  website_html   = replace(file("${path.module}/../web/index.html"), "__SHORTLINK_API_BASE__", local.api_base)
}

resource "azurerm_storage_account" "shortlink" {
  name                            = "stsl${local.suffix}"
  resource_group_name             = azurerm_resource_group.main.name
  location                        = azurerm_resource_group.main.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = true
}

resource "azurerm_storage_account_static_website" "shortlink" {
  storage_account_id = azurerm_storage_account.shortlink.id
  index_document     = "index.html"
}

resource "azurerm_storage_container" "deployment" {
  name                  = "function-packages"
  storage_account_id    = azurerm_storage_account.shortlink.id
  container_access_type = "private"
}

resource "azurerm_storage_table" "links" {
  name                 = "ShortLinks"
  storage_account_name = azurerm_storage_account.shortlink.name
}

resource "azurerm_service_plan" "shortlink" {
  name                = "plan-${var.prefix}-shortlink"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_function_app_flex_consumption" "shortlink" {
  name                        = "func-sl-${local.suffix}"
  resource_group_name         = azurerm_resource_group.main.name
  location                    = azurerm_resource_group.main.location
  service_plan_id             = azurerm_service_plan.shortlink.id
  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.shortlink.primary_blob_endpoint}${azurerm_storage_container.deployment.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.shortlink.primary_access_key
  runtime_name                = "python"
  runtime_version             = "3.12"
  maximum_instance_count      = 40
  instance_memory_in_mb       = 512
  https_only                  = true

  app_settings = {
    SHORTLINK_STORAGE = azurerm_storage_account.shortlink.primary_connection_string
    SHORTLINK_TABLE   = azurerm_storage_table.links.name
  }

  site_config {
    cors {
      allowed_origins = [local.website_origin]
    }
  }
}

# The static frontend is deployed by Terraform, including its API URL.
resource "azurerm_storage_blob" "index" {
  name                 = "index.html"
  storage_container_id = "${azurerm_storage_account.shortlink.id}/blobServices/default/containers/$web"
  type                 = "Block"
  content_type         = "text/html; charset=utf-8"
  cache_control        = "no-cache"
  source_content       = local.website_html
  content_md5          = md5(local.website_html)

  depends_on = [azurerm_storage_account_static_website.shortlink]
}
