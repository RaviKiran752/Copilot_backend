-- Operations Copilot Database Initialization Script
-- This script creates the necessary tables for the application

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Stations table
CREATE TABLE IF NOT EXISTS stations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    station_id VARCHAR(50) UNIQUE NOT NULL,
    location VARCHAR(255),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    capacity INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Devices (Chargers) table
CREATE TABLE IF NOT EXISTS devices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_id VARCHAR(50) UNIQUE NOT NULL,
    station_id VARCHAR(50) REFERENCES stations(station_id),
    device_type VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Station data (time series)
CREATE TABLE IF NOT EXISTS station_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    station_id VARCHAR(50) REFERENCES stations(station_id),
    timestamp TIMESTAMP NOT NULL,
    avg_soc DECIMAL(5, 2),
    swap_rate DECIMAL(5, 2),
    vehicle_count INTEGER,
    available_inventory INTEGER,
    congestion VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- SOC data (battery state of charge)
CREATE TABLE IF NOT EXISTS soc_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_id VARCHAR(50) REFERENCES devices(device_id),
    timestamp TIMESTAMP NOT NULL,
    soc DECIMAL(5, 2),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    discharging_time TIMESTAMP,
    charge_start_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Congestion predictions
CREATE TABLE IF NOT EXISTS congestion_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    station_id VARCHAR(50) REFERENCES stations(station_id),
    predicted_congestion DECIMAL(5, 4),
    risk_level VARCHAR(20),
    confidence DECIMAL(5, 4),
    vehicle_count INTEGER,
    available_inventory INTEGER,
    prediction_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Uptime predictions
CREATE TABLE IF NOT EXISTS uptime_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_id VARCHAR(50) REFERENCES devices(device_id),
    predicted_uptime DECIMAL(5, 4),
    predicted_soc DECIMAL(5, 2),
    risk_level VARCHAR(20),
    confidence DECIMAL(5, 4),
    prediction_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alerts
CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_id VARCHAR(100) UNIQUE NOT NULL,
    station_id VARCHAR(50),
    device_id VARCHAR(50),
    alert_type VARCHAR(50) NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    message TEXT,
    metric_value DECIMAL(10, 4),
    threshold DECIMAL(10, 4),
    is_acknowledged BOOLEAN DEFAULT false,
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMP,
    resolved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Recommendations
CREATE TABLE IF NOT EXISTS recommendations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    station_id VARCHAR(50),
    recommendation_type VARCHAR(50) NOT NULL,
    action TEXT NOT NULL,
    rationale TEXT,
    expected_impact TEXT,
    confidence DECIMAL(5, 4),
    priority VARCHAR(20),
    is_implemented BOOLEAN DEFAULT false,
    implemented_at TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Execution logs (audit trail)
CREATE TABLE IF NOT EXISTS execution_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_name VARCHAR(100) NOT NULL,
    status VARCHAR(20) NOT NULL,
    message TEXT,
    input_data JSONB,
    output_data JSONB,
    duration_ms INTEGER,
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_station_data_station_id ON station_data(station_id);
CREATE INDEX IF NOT EXISTS idx_station_data_timestamp ON station_data(timestamp);
CREATE INDEX IF NOT EXISTS idx_soc_data_device_id ON soc_data(device_id);
CREATE INDEX IF NOT EXISTS idx_soc_data_timestamp ON soc_data(timestamp);
CREATE INDEX IF NOT EXISTS idx_predictions_station_id ON congestion_predictions(station_id);
CREATE INDEX IF NOT EXISTS idx_predictions_timestamp ON congestion_predictions(prediction_timestamp);
CREATE INDEX IF NOT EXISTS idx_uptime_device_id ON uptime_predictions(device_id);
CREATE INDEX IF NOT EXISTS idx_alerts_station_id ON alerts(station_id);
CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at);
CREATE INDEX IF NOT EXISTS idx_execution_logs_task_name ON execution_logs(task_name);
CREATE INDEX IF NOT EXISTS idx_execution_logs_started_at ON execution_logs(started_at);

-- Insert sample station data
INSERT INTO stations (station_id, location, latitude, longitude, capacity) VALUES
    ('P0001', 'Downtown Hub A', 12.9716, 77.5946, 50),
    ('P0002', 'Airport Terminal', 12.9500, 77.6700, 75),
    ('P0003', 'Tech Park Station', 12.9352, 77.6245, 40)
ON CONFLICT (station_id) DO NOTHING;

-- Insert sample devices
INSERT INTO devices (device_id, station_id, device_type) VALUES
    ('BAT001', 'P0001', 'fast_charger'),
    ('BAT002', 'P0001', 'fast_charger'),
    ('BAT003', 'P0002', 'fast_charger'),
    ('BAT004', 'P0002', 'standard_charger'),
    ('BAT005', 'P0003', 'fast_charger')
ON CONFLICT (device_id) DO NOTHING;

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_stations_updated_at BEFORE UPDATE ON stations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_devices_updated_at BEFORE UPDATE ON devices
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO copilot;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO copilot;
