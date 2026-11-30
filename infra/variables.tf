variable "env" {
  type        = string
  description = "Give us the environment we are in dev or prod"
  validation {
    condition     = contains(["dev", "prod", "sbx"], var.env)
    error_message = "environment should be dev, prod or sdbx"
  }
}


variable "me_object_id" {
  type        = string
  description = "Object ID Entra ID of the developer who gets write access to the lake and the Key Vault (not a secret)"
}

variable "me_email" {
  type        = string
  sensitive   = true
  description = "my adress email for alert"
}
