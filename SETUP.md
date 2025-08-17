# == PostgreSQL (Ubuntu 22.04/24.04) ==

sudo apt update
sudo apt install -y postgresql postgresql-contrib

# Create database and user

sudo -u postgres psql
CREATE DATABASE newsdb;
CREATE USER newsapp WITH PASSWORD 'newsapp_password';
GRANT ALL PRIVILEGES ON DATABASE newsdb TO newsapp;
\c newsdb
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
\q

# Connection string:

# postgres://newsapp:newsapp_password@localhost:5432/newsdb

# Start/enable PostgreSQL (if not automatically started by install)

sudo systemctl enable --now postgresql

# == RabbitMQ (Ubuntu 22.04/24.04) ==

sudo apt update
sudo apt install -y rabbitmq-server

# Create app user and enable management

sudo rabbitmqctl add_user newsapp newsapp_password
sudo rabbitmqctl set_user_tags newsapp administrator
sudo rabbitmqctl set_permissions -p / newsapp "._" "._" ".\*"
sudo rabbitmq-plugins enable rabbitmq_management

sudo systemctl enable --now rabbitmq-server

# Management UI: http://localhost:15672

# Login: newsapp / newsapp_password

# == Redis (Ubuntu 22.04/24.04) ==

sudo apt update
sudo apt install -y redis-server
sudo systemctl enable --now redis-server

# Verify

redis-cli PING

# Expected: PONG
