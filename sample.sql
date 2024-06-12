CREATE TABLE shifts(desk TEXT,start_min INT,end_min INT CHECK(end_min>start_min));
INSERT INTO shifts VALUES
 ('hall',480,720),('hall',540,600),('hall',660,780),('hall',780,810),
 ('gate',510,700),('hall',820,840);
