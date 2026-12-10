variable "image" {
  type    = string
  default = "ghiles96/eventmanager-backend:latest"
}

variable "replicas" {
  type    = number
  default = 2
}

variable "db_host" {
  type    = string
  default = "postgres-service"
}

variable "db_secret_name" {
  type    = string
  default = "postgres-secret"
}
