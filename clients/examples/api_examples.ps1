# ============================================================================
# POWERSHELL INVOKE-WEBREQUEST COMMANDS - COMPREHENSIVE GUIDE
# ============================================================================
# Complete collection of API commands for all endpoints
# Copy and paste directly into PowerShell

$BASE_URL = "http://localhost:8000"
$HEADERS = @{"Content-Type" = "application/json"}

# ============================================================================
# SECTION 1: BASIC HEALTH & STATUS
# ============================================================================

# 1.1 - Health Check
Invoke-WebRequest -Uri "$BASE_URL/health" -Method Get

# 1.2 - Health Check with formatted output
(Invoke-WebRequest -Uri "$BASE_URL/health" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json

# 1.3 - Health Check and save to variable
$health = (Invoke-WebRequest -Uri "$BASE_URL/health" -Method Get).Content | ConvertFrom-Json
$health

# ============================================================================
# SECTION 2: INGEST STATION DATA - DIFFERENT SCENARIOS
# ============================================================================

# 2.1 - Normal congestion station
$station1 = @{
    timestamp = "2026-02-01T05:10:00Z"
    stationID = "P0249"
    avg_soc = 65.5
    location = "Downtown_Hub_A"
    swap_rate = 8.5
    vehicle_count = 12
    available_inventory = 8
    congestion = "mid"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/station-data" -Method Post -Headers $HEADERS -Body $station1

# 2.2 - CRITICAL congestion (high demand, low inventory)
$station2 = @{
    timestamp = "2026-02-01T05:10:00Z"
    stationID = "P0250"
    avg_soc = 25.2
    location = "Downtown_Hub_B"
    swap_rate = 15.0
    vehicle_count = 45
    available_inventory = 1
    congestion = "high"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/station-data" -Method Post -Headers $HEADERS -Body $station2

# 2.3 - LOW congestion (plenty of inventory)
$station3 = @{
    timestamp = "2026-02-01T05:10:00Z"
    stationID = "P0251"
    avg_soc = 95.0
    location = "Uptown_Hub_C"
    swap_rate = 2.1
    vehicle_count = 2
    available_inventory = 18
    congestion = "low"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/station-data" -Method Post -Headers $HEADERS -Body $station3

# 2.4 - Batch ingest multiple stations
$stations = @(
    @{stationID = "P0249"; avg_soc = 65.5; vehicle_count = 12; available_inventory = 8; congestion = "mid"; swap_rate = 8.5},
    @{stationID = "P0250"; avg_soc = 25.2; vehicle_count = 45; available_inventory = 1; congestion = "high"; swap_rate = 15.0},
    @{stationID = "P0251"; avg_soc = 95.0; vehicle_count = 2; available_inventory = 18; congestion = "low"; swap_rate = 2.1},
    @{stationID = "P0252"; avg_soc = 50.0; vehicle_count = 25; available_inventory = 5; congestion = "mid"; swap_rate = 11.0}
)

foreach ($station in $stations) {
    $data = @{
        timestamp = "2026-02-01T05:10:00Z"
        stationID = $station.stationID
        avg_soc = $station.avg_soc
        location = "Hub_District"
        swap_rate = $station.swap_rate
        vehicle_count = $station.vehicle_count
        available_inventory = $station.available_inventory
        congestion = $station.congestion
    } | ConvertTo-Json
    
    Invoke-WebRequest -Uri "$BASE_URL/api/v1/station-data" -Method Post -Headers $HEADERS -Body $data
}

# ============================================================================
# SECTION 3: INGEST SOC DATA - DIFFERENT SCENARIOS
# ============================================================================

# 3.1 - Normal battery (good SOC)
$battery1 = @{
    date = "2026-02-01"
    deviceId = "BATT_001"
    ts = "2026-02-01T05:10:00Z"
    lat = 40.7128
    lon = -74.0060
    soc = 85.5
    discharging_time = "2026-02-01T04:00:00Z"
    charge_start_time = "2026-02-01T03:00:00Z"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $battery1

# 3.2 - CRITICAL battery (very low SOC)
$battery2 = @{
    date = "2026-02-01"
    deviceId = "BATT_002"
    ts = "2026-02-01T05:10:00Z"
    lat = 40.7130
    lon = -74.0062
    soc = 15.3
    discharging_time = "2026-02-01T06:00:00Z"
    charge_start_time = "2026-02-01T07:00:00Z"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $battery2

# 3.3 - HIGH risk battery (below threshold)
$battery3 = @{
    date = "2026-02-01"
    deviceId = "BATT_003"
    ts = "2026-02-01T05:10:00Z"
    lat = 40.7125
    lon = -74.0065
    soc = 38.0
    discharging_time = "2026-02-01T05:30:00Z"
    charge_start_time = "2026-02-01T06:30:00Z"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $battery3

# 3.4 - Fully charged battery
$battery4 = @{
    date = "2026-02-01"
    deviceId = "BATT_004"
    ts = "2026-02-01T05:10:00Z"
    lat = 40.7132
    lon = -74.0061
    soc = 100.0
    discharging_time = "2026-02-01T02:00:00Z"
    charge_start_time = "2026-02-01T01:00:00Z"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $battery4

# 3.5 - Batch ingest multiple devices
$devices = @(
    @{deviceId = "BATT_001"; soc = 85.5; lat = 40.7128; lon = -74.0060},
    @{deviceId = "BATT_002"; soc = 15.3; lat = 40.7130; lon = -74.0062},
    @{deviceId = "BATT_003"; soc = 38.0; lat = 40.7125; lon = -74.0065},
    @{deviceId = "BATT_004"; soc = 100.0; lat = 40.7132; lon = -74.0061},
    @{deviceId = "BATT_005"; soc = 55.2; lat = 40.7129; lon = -74.0059}
)

foreach ($device in $devices) {
    $data = @{
        date = "2026-02-01"
        deviceId = $device.deviceId
        ts = "2026-02-01T05:10:00Z"
        lat = $device.lat
        lon = $device.lon
        soc = $device.soc
        discharging_time = "2026-02-01T04:00:00Z"
        charge_start_time = "2026-02-01T03:00:00Z"
    } | ConvertTo-Json
    
    Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $data
}

# ============================================================================
# SECTION 4: TRIGGER PREDICTIONS
# ============================================================================

# 4.1 - Basic trigger
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions/trigger" -Method Post -Headers $HEADERS

# 4.2 - Trigger and wait
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions/trigger" -Method Post -Headers $HEADERS
Start-Sleep -Seconds 3

# 4.3 - Trigger, wait, and get results
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions/trigger" -Method Post -Headers $HEADERS
Write-Host "Waiting for predictions..." -ForegroundColor Yellow
Start-Sleep -Seconds 3
Write-Host "Fetching results..." -ForegroundColor Cyan
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get

# ============================================================================
# SECTION 5: GET PREDICTIONS - VARIOUS FILTERS
# ============================================================================

# 5.1 - Get all predictions
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get

# 5.2 - Get all predictions with formatted output
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json -Depth 2

# 5.3 - Get limited predictions (top 5)
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions?limit=5" -Method Get

# 5.4 - Get predictions for specific station
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions?station_id=P0249" -Method Get

# 5.5 - Get predictions for specific station with formatting
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions?station_id=P0249" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json

# 5.6 - Get predictions and count
$predictions = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get).Content | ConvertFrom-Json
Write-Host "Total predictions: $($predictions.count)" -ForegroundColor Green

# 5.7 - Get predictions and filter by risk level
$predictions = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get).Content | ConvertFrom-Json
$critical = $predictions.predictions | Where-Object {$_.risk_level -eq "CRITICAL"}
Write-Host "Critical predictions: $($critical.Count)" -ForegroundColor Red

# 5.8 - Get predictions for multiple stations
foreach ($stationId in @("P0249", "P0250", "P0251")) {
    $pred = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions?station_id=$stationId" -Method Get).Content | ConvertFrom-Json
    Write-Host "$stationId - $($pred.predictions[0].risk_level)" -ForegroundColor Cyan
}

# ============================================================================
# SECTION 6: GET UPTIME STATUS - VARIOUS FILTERS
# ============================================================================

# 6.1 - Get all uptime status
Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime" -Method Get

# 6.2 - Get all uptime with formatted output
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json -Depth 2

# 6.3 - Get limited uptime results (top 5)
Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime?limit=5" -Method Get

# 6.4 - Get uptime for specific device
Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime?device_id=BATT_001" -Method Get

# 6.5 - Get uptime for specific device with formatting
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime?device_id=BATT_001" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json

# 6.6 - Get uptime and count devices
$uptime = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime" -Method Get).Content | ConvertFrom-Json
Write-Host "Total devices: $($uptime.count)" -ForegroundColor Green

# 6.7 - Get uptime and filter by risk level
$uptime = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime" -Method Get).Content | ConvertFrom-Json
$critical = $uptime.results | Where-Object {$_.risk_level -eq "CRITICAL"}
Write-Host "Critical devices: $($critical.Count)" -ForegroundColor Red

# 6.8 - Get uptime for multiple devices
foreach ($deviceId in @("BATT_001", "BATT_002", "BATT_003")) {
    $uptime = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime?device_id=$deviceId" -Method Get).Content | ConvertFrom-Json
    Write-Host "$deviceId - SOC: $($uptime.results[0].current_soc)% - Risk: $($uptime.results[0].risk_level)" -ForegroundColor Cyan
}

# ============================================================================
# SECTION 7: GET ALERTS - ALL LEVELS
# ============================================================================

# 7.1 - Get all alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts" -Method Get

# 7.2 - Get all alerts with formatting
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json -Depth 2

# 7.3 - Get CRITICAL alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=CRITICAL" -Method Get

# 7.4 - Get CRITICAL alerts formatted
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=CRITICAL" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json -Depth 2

# 7.5 - Get HIGH alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=HIGH" -Method Get

# 7.6 - Get MEDIUM alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=MEDIUM" -Method Get

# 7.7 - Get LOW alerts
Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=LOW" -Method Get

# 7.8 - Get alerts and count by risk level
$alerts = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts" -Method Get).Content | ConvertFrom-Json
$critical_count = ($alerts.alerts | Where-Object {$_.risk_level -eq "CRITICAL"}).Count
$high_count = ($alerts.alerts | Where-Object {$_.risk_level -eq "HIGH"}).Count
Write-Host "CRITICAL: $critical_count, HIGH: $high_count" -ForegroundColor Yellow

# 7.9 - Get alerts and show details
$alerts = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts" -Method Get).Content | ConvertFrom-Json
$alerts.alerts | Select-Object alert_id, @{N="Type"; E={$_.type}}, risk_level, message | Format-Table

# 7.10 - Get recent CRITICAL alerts only
$alerts = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts?risk_level=CRITICAL" -Method Get).Content | ConvertFrom-Json
$alerts.alerts | Select-Object station_id, device_id, risk_level, created_at | Format-Table

# ============================================================================
# SECTION 8: CLAUDE AI EXPLANATIONS
# ============================================================================

# 8.1 - Get congestion explanation
Invoke-WebRequest -Uri "$BASE_URL/api/v1/explanation/congestion?station_id=P0249" -Method Get

# 8.2 - Get congestion explanation formatted
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/explanation/congestion?station_id=P0249" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json

# 8.3 - Get congestion explanation and print explanation text
$response = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/explanation/congestion?station_id=P0249" -Method Get).Content | ConvertFrom-Json
Write-Host $response.explanation -ForegroundColor Cyan

# 8.4 - Get reroute recommendation
Invoke-WebRequest -Uri "$BASE_URL/api/v1/recommendation/reroute?station_id=P0249" -Method Get

# 8.5 - Get reroute recommendation formatted
(Invoke-WebRequest -Uri "$BASE_URL/api/v1/recommendation/reroute?station_id=P0249" -Method Get).Content | ConvertFrom-Json | ConvertTo-Json

# 8.6 - Get reroute recommendation and print text
$response = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/recommendation/reroute?station_id=P0249" -Method Get).Content | ConvertFrom-Json
Write-Host $response.recommendation -ForegroundColor Green

# 8.7 - Get explanations for multiple stations
foreach ($stationId in @("P0249", "P0250", "P0251")) {
    Write-Host "`n=== Station $stationId ===" -ForegroundColor Yellow
    $response = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/explanation/congestion?station_id=$stationId" -Method Get).Content | ConvertFrom-Json
    Write-Host $response.explanation -ForegroundColor Cyan
}

# ============================================================================
# SECTION 9: ERROR HANDLING & ADVANCED OPERATIONS
# ============================================================================

# 9.1 - Catch HTTP errors
try {
    $response = Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions?station_id=INVALID" -Method Get
}
catch {
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
}

# 9.2 - Check response status code
$response = Invoke-WebRequest -Uri "$BASE_URL/health" -Method Get
if ($response.StatusCode -eq 200) {
    Write-Host "Server is healthy" -ForegroundColor Green
} else {
    Write-Host "Server error" -ForegroundColor Red
}

# 9.3 - Retry logic with exponential backoff
$maxRetries = 3
$retryCount = 0
$backoffSeconds = 1

while ($retryCount -lt $maxRetries) {
    try {
        $response = Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions/trigger" -Method Post -Headers $HEADERS
        Write-Host "Success!" -ForegroundColor Green
        break
    }
    catch {
        $retryCount++
        if ($retryCount -lt $maxRetries) {
            Write-Host "Retry in $backoffSeconds seconds..." -ForegroundColor Yellow
            Start-Sleep -Seconds $backoffSeconds
            $backoffSeconds *= 2
        }
    }
}

# 9.4 - Continuous monitoring (run every 60 seconds)
for ($i = 0; $i -lt 5; $i++) {
    Write-Host "`n[$(Get-Date -Format 'HH:mm:ss')] Checking predictions..." -ForegroundColor Cyan
    $predictions = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get).Content | ConvertFrom-Json
    Write-Host "Total: $($predictions.count)" -ForegroundColor Green
    
    Start-Sleep -Seconds 60
}

# ============================================================================
# SECTION 10: COMPLETE WORKFLOW EXAMPLES
# ============================================================================

# 10.1 - Full test workflow
Write-Host "=== COMPLETE API TEST WORKFLOW ===" -ForegroundColor Green
Write-Host ""

# Step 1: Health check
Write-Host "1. Health Check" -ForegroundColor Cyan
$health = (Invoke-WebRequest -Uri "$BASE_URL/health" -Method Get).Content | ConvertFrom-Json
Write-Host "Status: $($health.status)" -ForegroundColor Green

# Step 2: Ingest data
Write-Host "`n2. Ingesting Data" -ForegroundColor Cyan
$stationData = @{timestamp="2026-02-01T05:10:00Z"; stationID="TEST_001"; avg_soc=75; location="Test"; swap_rate=10; vehicle_count=15; available_inventory=5; congestion="mid"} | ConvertTo-Json
Invoke-WebRequest -Uri "$BASE_URL/api/v1/station-data" -Method Post -Headers $HEADERS -Body $stationData | Out-Null
Write-Host "Station data ingested" -ForegroundColor Green

$socData = @{date="2026-02-01"; deviceId="TEST_BATT"; ts="2026-02-01T05:10:00Z"; lat=40.7; lon=-74; soc=80; discharging_time="2026-02-01T04:00:00Z"; charge_start_time="2026-02-01T03:00:00Z"} | ConvertTo-Json
Invoke-WebRequest -Uri "$BASE_URL/api/v1/soc-data" -Method Post -Headers $HEADERS -Body $socData | Out-Null
Write-Host "SOC data ingested" -ForegroundColor Green

# Step 3: Trigger predictions
Write-Host "`n3. Triggering Predictions" -ForegroundColor Cyan
Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions/trigger" -Method Post -Headers $HEADERS | Out-Null
Write-Host "Predictions triggered" -ForegroundColor Green

# Step 4: Wait and fetch results
Write-Host "`n4. Waiting for results..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

Write-Host "`n5. Fetching Results" -ForegroundColor Cyan
$predictions = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/predictions" -Method Get).Content | ConvertFrom-Json
Write-Host "Predictions: $($predictions.count)" -ForegroundColor Green

$uptime = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/uptime" -Method Get).Content | ConvertFrom-Json
Write-Host "Devices: $($uptime.count)" -ForegroundColor Green

$alerts = (Invoke-WebRequest -Uri "$BASE_URL/api/v1/alerts" -Method Get).Content | ConvertFrom-Json
Write-Host "Alerts: $($alerts.count)" -ForegroundColor Green

Write-Host "`n=== WORKFLOW COMPLETE ===" -ForegroundColor Green
