variable "image" {
  type    = string
  default = "ghiles96/eventmanager-backend:latest"
}

variable "replicas" {
  type    = number
  default = 2
}
