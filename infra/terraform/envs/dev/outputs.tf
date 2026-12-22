output "instance_id" {
  description = "Target for every aws ssm command"
  value       = aws_instance.server.id
}
