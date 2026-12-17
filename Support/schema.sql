CREATE DATABASE IF NOT EXISTS smart_student CHARACTER SET utf8mb4;
USE smart_student;

CREATE TABLE mock_tests (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	title VARCHAR(150) NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	duration INTEGER, 
	PRIMARY KEY (id)
);

CREATE TABLE resources (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	title VARCHAR(150) NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	url VARCHAR(300) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE subjects (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	subject_name VARCHAR(100) NOT NULL, 
	semester INTEGER, 
	credits INTEGER, 
	PRIMARY KEY (id)
);

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	`role` VARCHAR(10) NOT NULL, 
	course VARCHAR(100), 
	semester INTEGER, 
	login_count INTEGER, 
	last_login DATETIME, 
	PRIMARY KEY (id)
);

CREATE TABLE academic_performance (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	subject_id INTEGER NOT NULL, 
	marks FLOAT NOT NULL, 
	grade VARCHAR(3), 
	semester INTEGER, 
	PRIMARY KEY (id), 
	UNIQUE (student_id, subject_id), 
	FOREIGN KEY(student_id) REFERENCES users (id), 
	FOREIGN KEY(subject_id) REFERENCES subjects (id)
);

CREATE TABLE activity_log (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER, 
	action VARCHAR(150), 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE attendance (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	subject_id INTEGER NOT NULL, 
	attended_classes INTEGER NOT NULL, 
	total_classes INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (student_id, subject_id), 
	FOREIGN KEY(student_id) REFERENCES users (id), 
	FOREIGN KEY(subject_id) REFERENCES subjects (id)
);

CREATE TABLE placement_progress (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	aptitude_score FLOAT, 
	technical_score FLOAT, 
	coding_score FLOAT, 
	readiness_status VARCHAR(20), 
	PRIMARY KEY (id), 
	UNIQUE (student_id), 
	FOREIGN KEY(student_id) REFERENCES users (id)
);

CREATE TABLE questions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	test_id INTEGER NOT NULL, 
	text TEXT NOT NULL, 
	option_a VARCHAR(255) NOT NULL, 
	option_b VARCHAR(255) NOT NULL, 
	option_c VARCHAR(255) NOT NULL, 
	option_d VARCHAR(255) NOT NULL, 
	correct VARCHAR(1) NOT NULL, 
	marks INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(test_id) REFERENCES mock_tests (id)
);

CREATE TABLE test_results (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	test_id INTEGER NOT NULL, 
	score INTEGER NOT NULL, 
	total INTEGER NOT NULL, 
	percentage FLOAT NOT NULL, 
	date DATETIME, 
	performance_level VARCHAR(20), 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_id) REFERENCES users (id), 
	FOREIGN KEY(test_id) REFERENCES mock_tests (id)
);
