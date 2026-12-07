variable "region"       { default = "ap-south-1" }
variable "project_name" { default = "three-tier" }
variable "vpc_cidr"     { default = "10.0.0.0/16" }
variable "alert_email" {
  description = "Email that receives CloudWatch alarm notifications"
}