CREATE TABLE IF NOT EXISTS tbl_counselor (
  counselor_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  age INT,
  gender VARCHAR(50),
  ethnicity VARCHAR(50),
  specialization VARCHAR(100),
  counselor_language VARCHAR(100),
  counselor_modality VARCHAR(100),
  experience_years INT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tbl_counselor_profile (
  profile_id INT AUTO_INCREMENT PRIMARY KEY,
  counselor_id INT NOT NULL,
  about_me TEXT,
  expertise_tags VARCHAR(255),
  helpful_thought_1 VARCHAR(255),
  helpful_thought_2 VARCHAR(255),
  modality_desc TEXT NOT NULL,
  image VARCHAR(255) NOT NULL,
  FOREIGN KEY (counselor_id) REFERENCES tbl_counselor (counselor_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tbl_counselor_availability (
  avail_id INT AUTO_INCREMENT PRIMARY KEY,
  counselor_id INT NOT NULL,
  time_block VARCHAR(40) NOT NULL,
  UNIQUE KEY uq_counselor_block (counselor_id, time_block),
  FOREIGN KEY (counselor_id) REFERENCES tbl_counselor (counselor_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tbl_request (
  request_id INT AUTO_INCREMENT PRIMARY KEY,
  client_name VARCHAR(100) NOT NULL,
  client_email VARCHAR(255) NOT NULL,
  counselor_id INT NOT NULL,
  compatibility_score DECIMAL(5,2),
  status VARCHAR(50) DEFAULT 'Pending',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  client_age INT,
  client_gender VARCHAR(20),
  client_ethnicity VARCHAR(50),
  client_issue VARCHAR(100),
  prev_exp INT,
  preferred_language VARCHAR(50),
  preferred_modality VARCHAR(50),
  preferred_c_gender VARCHAR(20),
  FOREIGN KEY (counselor_id) REFERENCES tbl_counselor (counselor_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tbl_enquiry (
  enquiry_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(255) NOT NULL,
  subject VARCHAR(200),
  message TEXT NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'New',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tbl_user (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(50) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
