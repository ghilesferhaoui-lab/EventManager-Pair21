terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.20"
    }
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = var.kube_context
}

module "postgres" {
  source = "./modules/postgres"
}

module "backend" {
  source         = "./modules/backend"
  db_host        = module.postgres.service_name
  db_secret_name = module.postgres.secret_name
  depends_on     = [module.postgres]
}

module "frontend" {
  source       = "./modules/frontend"
  api_base_url = "http://${var.laptop_a_ip}:8000"
}
