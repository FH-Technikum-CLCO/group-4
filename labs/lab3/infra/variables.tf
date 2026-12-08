variable "location" {
  description = "Azure region for all resources."
  type        = string
  default     = "francecentral"
}

variable "prefix" {
  description = "Short name prefix used for all resources of the mini app."
  type        = string
  default     = "group4-miniapp"
}
