variable "db_user" {
  type    = string
  default = "postgres"
}

variable "db_password" {
  type      = string
  default   = "dbpass123"
  sensitive = true
}

variable "db_name" {
  type    = string
  default = "eventsdb"
}
