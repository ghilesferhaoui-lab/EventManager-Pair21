variable "image" {
  type    = string
  default = "ghiles96/eventmanager-frontend:latest"
}
variable "api_base_url" { type = string }
variable "replicas" {
  type    = number
  default = 2
}
