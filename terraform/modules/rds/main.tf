resource "random_password" "db" {
  length  = 20
    special = false
    }

    resource "aws_db_subnet_group" "main" {
      name       = "${var.project_name}-db-subnets"
        subnet_ids = var.db_subnet_ids
        }

        resource "aws_db_instance" "main" {
          identifier             = "${var.project_name}-db"
            engine                 = "mysql"
              engine_version         = "8.0"
                instance_class         = "db.t3.micro"
                  allocated_storage      = 20
                    storage_encrypted      = true
                      db_name                = "appdb"
                        username               = "admin"
                          password               = random_password.db.result
                            db_subnet_group_name   = aws_db_subnet_group.main.name
                              vpc_security_group_ids = [var.rds_sg_id]
                                publicly_accessible    = false
                                  multi_az               = false
                                    skip_final_snapshot    = true
                                    }

                                    resource "aws_secretsmanager_secret" "db" {
                                      name                    = "${var.project_name}-db-credentials"
                                        recovery_window_in_days = 0
                                        }

                                        resource "aws_secretsmanager_secret_version" "db" {
                                          secret_id = aws_secretsmanager_secret.db.id
                                            secret_string = jsonencode({
                                                host     = aws_db_instance.main.address
                                                    port     = 3306
                                                        dbname   = "appdb"
                                                            username = "admin"
                                                                password = random_password.db.result
                                                                  })
                                                                  }