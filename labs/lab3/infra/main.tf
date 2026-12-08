terraform {
  required_version = ">= 1.14, < 2.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # Same remote state storage as lab 2, with its own state file.
  backend "azurerm" {
    use_azuread_auth     = true
    storage_account_name = "tfstategroup22026"
    container_name       = "tfstatelabs"
    key                  = "group-4-mini-app.tfstate"
  }
}

provider "azurerm" {
  resource_provider_registrations = "none"

  features {}
}

# Base of the mini app: one resource group that all further services go into.
# Teammates add their services in their own files (for example api.tf, ai.tf)
# on their own branches and reference this resource group.
resource "azurerm_resource_group" "main" {
  name     = "rg-${var.prefix}"
  location = var.location

  tags = {
    course  = "cloud-computing"
    lab     = "mini-app"
    managed = "terraform"
  }
}
