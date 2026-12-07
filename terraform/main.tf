module "network" {
  source       = "./modules/network"
  project_name = var.project_name
  vpc_cidr     = var.vpc_cidr
}

module "security" {
  source       = "./modules/security"
  project_name = var.project_name
  vpc_id       = module.network.vpc_id
}

module "rds" {
  source        = "./modules/rds"
  project_name  = var.project_name
  db_subnet_ids = module.network.db_subnet_ids
  rds_sg_id     = module.security.rds_sg_id
}

module "ecr" {
  source       = "./modules/ecr"
  project_name = var.project_name
}

module "alb" {
  source            = "./modules/alb"
  project_name      = var.project_name
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  alb_sg_id         = module.security.alb_sg_id
}

module "ecs" {
  source           = "./modules/ecs"
  project_name     = var.project_name
  region           = var.region
  app_subnet_ids   = module.network.app_subnet_ids
  ecs_sg_id        = module.security.ecs_sg_id
  target_group_arn = module.alb.target_group_arn
  repository_url   = module.ecr.repository_url
  secret_arn       = module.rds.secret_arn
}

module "monitoring" {
  source        = "./modules/monitoring"
  project_name  = var.project_name
  cluster_name  = "three-tier-cluster"
  service_name  = "three-tier-service"
  alb_name      = "three-tier-alb"
  db_identifier = "three-tier-db"
  alert_email   = var.alert_email
}