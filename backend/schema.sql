-- 家庭点餐系统建表脚本（MariaDB / MySQL 通用）
-- 说明：直接运行 python app.py 也会自动建表；此文件供手工初始化参考。
CREATE DATABASE IF NOT EXISTS cook_home DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cook_home;

CREATE TABLE IF NOT EXISTS ingredients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(64) NOT NULL UNIQUE,
  unit VARCHAR(16) NOT NULL DEFAULT '份',
  price DECIMAL(10,4) NOT NULL DEFAULT 0 COMMENT '单价：元/单位，4位小数',
  stock DECIMAL(10,2) NOT NULL DEFAULT 0 COMMENT '库存，负数表示缺口',
  updated_at DATETIME NULL ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dishes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(64) NOT NULL UNIQUE,
  category VARCHAR(16) NOT NULL DEFAULT '其他',
  description TEXT,
  steps TEXT COMMENT '做法步骤，一行一步',
  image VARCHAR(120) NULL COMMENT '菜品照片文件名（uploads/ 目录）',
  created_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dish_ingredients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  dish_id INT NOT NULL,
  ingredient_id INT NOT NULL,
  quantity DECIMAL(10,2) NOT NULL DEFAULT 0,
  UNIQUE KEY uq_dish_ingredient (dish_id, ingredient_id),
  CONSTRAINT fk_di_dish FOREIGN KEY (dish_id) REFERENCES dishes (id) ON DELETE CASCADE,
  CONSTRAINT fk_di_ing FOREIGN KEY (ingredient_id) REFERENCES ingredients (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS orders (
  id INT AUTO_INCREMENT PRIMARY KEY,
  dish_id INT NULL,
  dish_name VARCHAR(64) NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  unit_cost DECIMAL(10,2) NOT NULL DEFAULT 0,
  cost DECIMAL(10,2) NOT NULL DEFAULT 0,
  note VARCHAR(200) NULL,
  ordered_at DATETIME NOT NULL,
  KEY idx_orders_ordered_at (ordered_at),
  CONSTRAINT fk_order_dish FOREIGN KEY (dish_id) REFERENCES dishes (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS order_usage (
  id INT AUTO_INCREMENT PRIMARY KEY,
  order_id INT NOT NULL,
  ingredient_id INT NULL,
  unit VARCHAR(16) NULL,
  quantity DECIMAL(12,2) NOT NULL,
  CONSTRAINT fk_usage_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
  CONSTRAINT fk_usage_ing FOREIGN KEY (ingredient_id) REFERENCES ingredients (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS budgets (
  month VARCHAR(7) PRIMARY KEY,
  amount DECIMAL(10,2) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
