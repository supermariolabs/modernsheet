-- How many reports came in each day (nothing else is stored here).
CREATE TABLE IF NOT EXISTS reports (day TEXT PRIMARY KEY, n INTEGER NOT NULL);
