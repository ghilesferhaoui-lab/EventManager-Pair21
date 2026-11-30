
# 1. Persistent storage for SQLite
resource "kubernetes_persistent_volume_claim_v1" "sqlite" {
  metadata {
    name = "sqlite-pvc"
  }

  spec {
    access_modes = ["ReadWriteOnce"]

    resources {
      requests = {
        storage = "1Gi"
      }
    }
  }

  # Do not wait for the PVC to become Bound.
  # Kubernetes uses WaitForFirstConsumer, so the Pod must exist first.
  wait_until_bound = false
}

# 2. Backend deployment
resource "kubernetes_deployment_v1" "backend" {
  metadata {
    name = "backend-deployment"

    labels = {
      app = "backend"
    }
  }

  spec {
    replicas = 2

    selector {
      match_labels = {
        app = "backend"
      }
    }

    template {
      metadata {
        labels = {
          app = "backend"
        }
      }

      spec {
        security_context {
          run_as_non_root = true
          run_as_user     = 1000
          fs_group        = 1000
        }

        container {
          name  = "backend"
          image = "ghiles96/eventmanager-backend:latest"

          port {
            container_port = 8000
          }

          liveness_probe {
            http_get {
              path = "/events/"
              port = 8000
            }

            initial_delay_seconds = 5
            period_seconds        = 10
          }

          readiness_probe {
            http_get {
              path = "/events/"
              port = 8000
            }

            initial_delay_seconds = 3
            period_seconds        = 5
          }

          volume_mount {
            name       = "sqlite-storage"
            mount_path = "/app/data"
          }
        }

        volume {
          name = "sqlite-storage"

          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.sqlite.metadata[0].name
          }
        }
      }
    }
  }
}

# 3. Internal backend service
resource "kubernetes_service_v1" "backend" {
  metadata {
    name = "backend-service"
  }

  spec {
    type = "ClusterIP"

    selector = {
      app = "backend"
    }

    port {
      port        = 8000
      target_port = 8000
      protocol    = "TCP"
    }
  }
}
