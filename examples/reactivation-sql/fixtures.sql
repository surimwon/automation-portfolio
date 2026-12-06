CREATE TABLE users(user_id TEXT PRIMARY KEY,email TEXT,current_plan TEXT,country TEXT);
CREATE TABLE payments(payment_id TEXT PRIMARY KEY,user_id TEXT,status TEXT,amount INTEGER,refunded INTEGER,paid_at TEXT);
CREATE TABLE marketing_consent(user_id TEXT PRIMARY KEY,email_opt_in INTEGER);
INSERT INTO users VALUES ('U001','user001@example.com','free','US'),('U002','user002@example.com','pro','US'),('U003','user003@example.com','free','US'),('U004','user004@example.com','free','KR'),('U005','user005@example.com','free','US'),('U006','user006@example.com','free','US'),('U007','user007@example.com','free','US'),('U008','user008@example.com','free','US');
INSERT INTO payments VALUES ('P01','U001','succeeded',2900,0,'2026-05-01'),('P02','U001','succeeded',2900,0,'2026-04-01'),('P03','U002','succeeded',2900,0,'2026-05-01'),('P04','U003','succeeded',2900,0,'2026-05-01'),('P05','U004','succeeded',2900,0,'2026-05-01'),('P06','U005','failed',2900,0,'2026-05-01'),('P07','U006','succeeded',2900,1,'2026-05-01'),('P08','U008','succeeded',2900,0,'2026-06-18');
INSERT INTO marketing_consent VALUES ('U001',1),('U002',1),('U003',0),('U004',1),('U005',1),('U006',1),('U007',1),('U008',1);
