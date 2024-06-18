CREATE TABLE duty (
    desk TEXT NOT NULL,
    worker TEXT NOT NULL,
    start_min INTEGER NOT NULL,
    end_min INTEGER NOT NULL CHECK (end_min > start_min)
);
CREATE INDEX per_worker ON duty (worker, start_min, end_min, desk);

CREATE TABLE target (
    desk TEXT NOT NULL,
    count INTEGER NOT NULL CHECK (count > 0),
    start_min INTEGER NOT NULL,
    end_min INTEGER NOT NULL CHECK (end_min > start_min)
);
CREATE INDEX per_desk ON target (desk, start_min, end_min);
