DROP TABLE IF EXISTS PitStop CASCADE;
DROP TABLE IF EXISTS LapTime CASCADE;
DROP TABLE IF EXISTS QualifyingResult CASCADE;
DROP TABLE IF EXISTS RaceResult CASCADE;
DROP TABLE IF EXISTS Race CASCADE;
DROP TABLE IF EXISTS Status CASCADE;
DROP TABLE IF EXISTS Constructor CASCADE;
DROP TABLE IF EXISTS Driver CASCADE;
DROP TABLE IF EXISTS Circuit CASCADE;
DROP TABLE IF EXISTS Season CASCADE;

CREATE TABLE Season (
    year INT PRIMARY KEY CHECK (year >= 1950),
    num_rounds INT CHECK (num_rounds > 0)
);

CREATE TABLE Circuit (
    circuit_id INT PRIMARY KEY,
    circuit_name VARCHAR(100) NOT NULL,
    location VARCHAR(100),
    country VARCHAR(60),
    length_km NUMERIC(5,3) CHECK (length_km > 0)
);

CREATE TABLE Driver (
    driver_id INT PRIMARY KEY,
    code CHAR(3),
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    nationality VARCHAR(50),
    date_of_birth DATE
);

CREATE TABLE Constructor (
    constructor_id INT PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    nationality VARCHAR(50)
);

CREATE TABLE Status (
    status_id INT PRIMARY KEY,
    description VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE Race (
    race_id INT PRIMARY KEY,
    year INT NOT NULL REFERENCES Season(year) ON UPDATE CASCADE,
    circuit_id INT NOT NULL REFERENCES Circuit(circuit_id),
    round INT NOT NULL CHECK (round > 0),
    race_name VARCHAR(100) NOT NULL,
    race_date DATE NOT NULL,
    UNIQUE(year, round)
);

CREATE TABLE RaceResult (
    result_id INT PRIMARY KEY,
    race_id INT NOT NULL REFERENCES Race(race_id) ON DELETE CASCADE,
    driver_id INT NOT NULL REFERENCES Driver(driver_id),
    constructor_id INT NOT NULL REFERENCES Constructor(constructor_id),
    status_id INT NOT NULL REFERENCES Status(status_id),
    car_number INT,
    grid_position INT CHECK (grid_position >= 0),   
    finish_position INT CHECK (finish_position > 0), 
    points  NUMERIC(4,1) NOT NULL DEFAULT 0 CHECK (points >= 0),
    laps_completed INT CHECK (laps_completed >= 0),
    fastest_lap_time NUMERIC(7,3) CHECK (fastest_lap_time > 0), 
    UNIQUE(race_id, driver_id)
);

CREATE TABLE QualifyingResult (
    qual_id INT PRIMARY KEY,
    race_id INT NOT NULL REFERENCES Race(race_id) ON DELETE CASCADE,
    driver_id INT NOT NULL REFERENCES Driver(driver_id),
    constructor_id INT NOT NULL REFERENCES Constructor(constructor_id),
    position INT NOT NULL CHECK (position > 0),
    q1_time NUMERIC(7,3) CHECK (q1_time > 0),
    q2_time NUMERIC(7,3) CHECK (q2_time > 0),
    q3_time NUMERIC(7,3) CHECK (q3_time > 0),
    UNIQUE(race_id, driver_id),
    UNIQUE(race_id, position)
);

CREATE TABLE LapTime (
    result_id INT NOT NULL REFERENCES RaceResult(result_id) ON DELETE CASCADE,
    lap_number INT NOT NULL CHECK (lap_number > 0),
    lap_time NUMERIC(7,3) CHECK (lap_time > 0),
    position INT CHECK (position > 0),
    tyre_compound VARCHAR(15),
    tyre_life INT CHECK (tyre_life >= 0),
    PRIMARY KEY(result_id, lap_number)
);

CREATE TABLE PitStop (
    result_id INT NOT NULL REFERENCES RaceResult(result_id) ON DELETE CASCADE,
    stop_number INT NOT NULL CHECK (stop_number > 0),
    lap INT NOT NULL CHECK (lap > 0),
    pit_duration NUMERIC(6,3) CHECK (pit_duration > 0),
    PRIMARY KEY(result_id, stop_number)
);