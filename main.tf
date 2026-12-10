
terraform {
  backend "local" {
    path = "C:/Users/hp/tfstate/terraform.tfstate"
  }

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

module "backend" {
  source = "./modules/backend"
}

module "frontend" {
  source       = "./modules/frontend"
  api_base_url = "http://${var.laptop_a_ip}:8000"
}

module "postgres" {
  source = "./modules/postgres"
}
