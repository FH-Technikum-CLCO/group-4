terraform {
  required_version = ">= 1.14, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  backend "azurerm" {
    use_azuread_auth     = true
    storage_account_name = "tfstategroup22026"
    container_name       = "tfstatelabs"
    key                  = "group-4-lab.tfstate"
  }
}

provider "azurerm" {
  resource_provider_registrations = "none"

  features {}
}

data "azurerm_client_config" "current" {}

resource "azurerm_resource_group" "lab" {
  name     = "rg-group4-blob-demo"
  location = "francecentral"
}

resource "azurerm_storage_account" "demo" {
  name                            = "labgroup4${substr(sha256(data.azurerm_client_config.current.subscription_id), 0, 10)}"
  resource_group_name             = azurerm_resource_group.lab.name
  location                        = azurerm_resource_group.lab.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "demo" {
  name                  = "lab-files"
  storage_account_id    = azurerm_storage_account.demo.id
  container_access_type = "private"
}

output "storage_account_name" {
  value = azurerm_storage_account.demo.name
}

output "storage_container_name" {
  value = azurerm_storage_container.demo.name
}

output "blob_service_url" {
  value = azurerm_storage_account.demo.primary_blob_endpoint
}
