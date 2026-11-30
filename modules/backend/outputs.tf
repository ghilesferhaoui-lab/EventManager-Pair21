output "service_name" {
  value = kubernetes_service_v1.backend.metadata[0].name
}

output "pvc_name" {
  value = kubernetes_persistent_volume_claim_v1.sqlite.metadata[0].name
}
