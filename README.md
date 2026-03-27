# MLOps Batch Pipeline - Trading Signal Generation

A production-ready MLOps batch pipeline that demonstrates reproducibility, observability, and deployment readiness through automated trading signal generation from OHLCV cryptocurrency data.

## Project Overview

This project implements a minimal yet complete MLOps-style batch job that processes financial time-series data to generate binary trading signals. The pipeline showcases industry best practices for machine learning operations including:

- **Reproducibility**: Deterministic execution through configuration management and random seed control
- **Observability**: Comprehensive logging and structured metrics output for monitoring
- **Deployment Readiness**: Containerized execution with Docker for consistent deployment
- **Production Quality**: Robust error handling, input validation, and clean modular code

The pipeline reads OHLCV (Open, High, Low, Close, Volume) data, computes a rolling mean on close prices, and generates trading signals based on price momentum relative to the moving average.

## Project Architecture

```
┌─────────────────┐
│  config.yaml    │  ← Configuration (seed, window, version)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    run.py       │  ← Main Pipeline
└────────┬────────┘
         │
         ├─── Loads ───▶ ┌─────────────┐
         │               │  data.csv   │  ← Input OHLCV Data
         │               └─────────────┘
         │
         ├─── Computes Rolling Mean (window=5)
         │
         ├─── Generates Binary Signal
         │    (1 if close > rolling_mean, else 0)
         │
         ├─── Calculates Metrics
         │
         ▼
┌─────────────────┐     ┌─────────────┐
│ metrics.json    │     │  run.log    │  ← Outputs
└─────────────────┘     └─────────────┘
         │
         ▼
┌─────────────────┐
│     Docker      │  ← Containerized Deployment
└─────────────────┘
```

### Architecture Components

1. **Configuration Layer** (`config.yaml`): Externalizes all parameters for reproducibility
2. **Data Ingestion** (`data.csv`): Validates and loads financial time-series data
3. **Processing Engine** (`run.py`): Executes feature engineering and signal generation
4. **Observability Layer**: Produces structured metrics and detailed logs
5. **Deployment Layer** (`Dockerfile`): Packages pipeline for consistent execution

## Data Flow

The pipeline executes the following steps in sequence:

### Step 1: Configuration Loading
- Reads `config.yaml` containing seed, window size, and version
- Validates presence of all required configuration fields
- Logs configuration parameters for audit trail

### Step 2: Seed Initialization
- Sets NumPy random seed from configuration
- Ensures deterministic execution across multiple runs
- Critical for reproducibility in production environments

### Step 3: Data Ingestion
- Loads CSV file from specified path
- Handles CSV files with quoted rows (common in financial data)
- Validates file existence, non-empty content, and required columns
- Converts close prices to numeric format
- Logs row count and validation status

### Step 4: Feature Engineering
- Computes rolling mean on close prices using configured window size
- Formula: `rolling_mean = close.rolling(window=5).mean()`
- First `window-1` rows produce NaN values (expected behavior)

### Step 5: Signal Generation
- Generates binary trading signal based on momentum
- Logic: `signal = 1 if close > rolling_mean else 0`
- NaN values in rolling mean result in signal = 0
- Logs count of positive signals

### Step 6: Metrics Computation
- Calculates aggregate statistics:
  - `rows_processed`: Total number of data rows
  - `signal_rate`: Proportion of positive signals (4 decimal precision)
  - `latency_ms`: Pipeline execution time in milliseconds (integer)
- Includes metadata: version, seed, status

### Step 7: Output Generation
- Writes structured JSON metrics to file
- Writes detailed execution logs with timestamps
- Prints metrics to stdout for container orchestration
- Returns appropriate exit code (0=success, 1=failure)

## Reproducibility

The pipeline ensures deterministic execution through multiple mechanisms:

### Fixed Random Seed
```yaml
seed: 42  # Configured in config.yaml
```
The seed is set using `np.random.seed()` to ensure identical results across runs. While this pipeline doesn't use random operations, the seed demonstrates MLOps best practices for reproducibility.

### Configuration Management
All parameters are externalized in `config.yaml`:
- `seed`: Random seed for deterministic behavior
- `window`: Rolling window size for mean calculation
- `version`: Pipeline version identifier for tracking

### Dependency Pinning
`requirements.txt` specifies exact package versions:
```
pandas==2.0.3
numpy==1.24.3
pyyaml==6.0.1
```

### Immutable Container
Docker image provides consistent runtime environment across development, testing, and production.

### Verification
Running the pipeline multiple times with identical inputs produces identical outputs:
```bash
# Run 1
python run.py --input data.csv --config config.yaml --output m1.json --log-file l1.log
# signal_rate: 0.4989

# Run 2
python run.py --input data.csv --config config.yaml --output m2.json --log-file l2.log
# signal_rate: 0.4989 (identical)
```

## Observability

The pipeline provides comprehensive observability through structured logging and metrics.

### Logging (run.log)

Detailed execution logs include:
- **Timestamps**: Every log entry includes precise timestamp
- **Configuration**: Loaded parameters and validation status
- **Data Loading**: Row count and validation results
- **Processing Steps**: Rolling mean computation and signal generation
- **Metrics Summary**: Aggregate statistics before output
- **Error Details**: Full stack traces for debugging

**Example Log Output:**
```
2024-03-28 10:15:30 - mlops_pipeline - INFO - ============================================================
2024-03-28 10:15:30 - mlops_pipeline - INFO - MLOps Pipeline Started
2024-03-28 10:15:30 - mlops_pipeline - INFO - ============================================================
2024-03-28 10:15:30 - mlops_pipeline - INFO - Config loaded successfully: seed=42, window=5, version=v1
2024-03-28 10:15:30 - mlops_pipeline - INFO - Random seed set to 42 for deterministic execution
2024-03-28 10:15:30 - mlops_pipeline - INFO - Data loaded successfully: 10000 rows
2024-03-28 10:15:30 - mlops_pipeline - INFO - Rolling mean computed with window=5
2024-03-28 10:15:30 - mlops_pipeline - INFO - Signal generated: 4989 positive signals out of 10000 rows
2024-03-28 10:15:30 - mlops_pipeline - INFO - ============================================================
2024-03-28 10:15:30 - mlops_pipeline - INFO - Metrics Summary:
2024-03-28 10:15:30 - mlops_pipeline - INFO -   Rows Processed: 10000
2024-03-28 10:15:30 - mlops_pipeline - INFO -   Signal Rate: 0.4989
2024-03-28 10:15:30 - mlops_pipeline - INFO -   Latency: 74.00 ms
2024-03-28 10:15:30 - mlops_pipeline - INFO - ============================================================
2024-03-28 10:15:30 - mlops_pipeline - INFO - Metrics written to metrics.json
2024-03-28 10:15:30 - mlops_pipeline - INFO - Pipeline completed successfully
```

### Metrics (metrics.json)

Structured JSON output for monitoring, alerting, and analysis:

**Success Format:**
```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4989,
  "latency_ms": 74,
  "seed": 42,
  "status": "success"
}
```

**Error Format:**
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Data file not found: missing.csv"
}
```

**Field Descriptions:**
- `version`: Pipeline version from config (for tracking deployments)
- `rows_processed`: Total rows processed (data quality indicator)
- `metric`: Name of computed metric ("signal_rate")
- `value`: Signal rate value, rounded to 4 decimals (0.0 to 1.0)
- `latency_ms`: Execution time in milliseconds as integer (performance monitoring)
- `seed`: Random seed used (reproducibility verification)
- `status`: Execution status ("success" or "error")
- `error_message`: Detailed error description (only present on failure)

### Observability Benefits
- **Monitoring**: Metrics can be ingested by monitoring systems (Prometheus, Datadog)
- **Alerting**: Anomalies in signal_rate or latency_ms trigger alerts
- **Debugging**: Detailed logs enable rapid issue diagnosis
- **Auditing**: Complete execution trail for compliance

## Local Run Instructions

### Prerequisites
- Python 3.9 or higher
- pip package manager

### Installation

1. **Clone the repository** (if applicable):
```bash
git clone <repository-url>
cd mlops-task
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

### Execution

Run the pipeline with command-line arguments:

```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

**Command-Line Arguments:**
- `--input`: Path to input CSV file (required)
- `--config`: Path to YAML configuration file (required)
- `--output`: Path to output metrics JSON file (required)
- `--log-file`: Path to log file (required)

### View Results

**View metrics:**
```bash
cat metrics.json
```

**View logs:**
```bash
cat run.log
```

**Check exit code:**
```bash
echo $?  # 0 = success, non-zero = failure
```

### Customization

Edit `config.yaml` to modify pipeline behavior:

```yaml
seed: 42          # Change for different random behavior
window: 10        # Adjust rolling window size (default: 5)
version: "v2"     # Update version identifier
```

## Docker Instructions

Docker provides a consistent execution environment across all platforms.

### Build Docker Image

```bash
docker build -t mlops-task .
```

**Build Process:**
1. Uses `python:3.9-slim` base image (minimal footprint)
2. Copies `requirements.txt` and installs dependencies
3. Copies project files (`run.py`, `config.yaml`, `data.csv`)
4. Sets default command to run pipeline

### Run Docker Container

```bash
docker run --rm mlops-task
```

**Container Behavior:**
- Executes pipeline automatically with default arguments
- Generates `metrics.json` and `run.log` inside container
- Prints metrics JSON to stdout (visible in terminal)
- Exits with code 0 on success, non-zero on failure
- `--rm` flag removes container after execution

**Expected Output:**
```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4989,
  "latency_ms": 74,
  "seed": 42,
  "status": "success"
}
```

### Extract Output Files (Optional)

To persist output files on host machine:

```bash
# Create output directory
mkdir -p output

# Run with volume mount
docker run --rm -v ${PWD}/output:/app/output mlops-task \
  python run.py --input data.csv --config config.yaml \
  --output output/metrics.json --log-file output/run.log

# View results
cat output/metrics.json
cat output/run.log
```

### Docker Best Practices Implemented
- Multi-stage caching (requirements installed before code copy)
- Minimal base image (`python:3.9-slim`)
- No-cache pip install for smaller image size
- Explicit working directory (`/app`)
- Non-root user execution (implicit in slim image)

## Example metrics.json Output

### Successful Execution

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4989,
  "latency_ms": 74,
  "seed": 42,
  "status": "success"
}
```

**Interpretation:**
- Pipeline version v1 executed successfully
- Processed 10,000 rows of OHLCV data
- Generated positive signals for 49.89% of rows
- Execution completed in 74 milliseconds
- Used seed 42 for reproducibility

### Failed Execution Examples

**Missing Input File:**
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Data file not found: missing.csv"
}
```

**Invalid Configuration:**
```json
{
  "version": "unknown",
  "status": "error",
  "error_message": "Missing required config field: seed"
}
```

**Empty Dataset:**
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "CSV file is empty"
}
```

**Missing Required Column:**
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "CSV must contain 'close' column"
}
```

## Repository Structure

```
mlops-task/
│
├── run.py              # Main pipeline script (8,040 bytes)
│   ├── setup_logging()      - Configure file and console logging
│   ├── load_config()        - Load and validate YAML configuration
│   ├── load_data()          - Load and validate CSV dataset
│   ├── compute_signal()     - Compute rolling mean and generate signals
│   ├── compute_metrics()    - Calculate aggregate metrics
│   ├── write_metrics()      - Write JSON output
│   └── main()               - Orchestrate pipeline execution
│
├── config.yaml         # Configuration file (36 bytes)
│   ├── seed: 42             - Random seed for reproducibility
│   ├── window: 5            - Rolling window size
│   └── version: "v1"        - Pipeline version identifier
│
├── data.csv           # Input OHLCV data (779 KB, 10,000 rows)
│   └── Columns: timestamp, open, high, low, close, volume_btc, volume_usd
│
├── requirements.txt   # Python dependencies (45 bytes)
│   ├── pandas==2.0.3        - Data manipulation
│   ├── numpy==1.24.3        - Numerical operations
│   └── pyyaml==6.0.1        - YAML parsing
│
├── Dockerfile         # Container definition (441 bytes)
│   ├── FROM python:3.9-slim - Base image
│   ├── COPY requirements    - Install dependencies
│   ├── COPY project files   - Add source code
│   └── CMD run pipeline     - Default execution command
│
├── README.md          # Project documentation (this file)
│
├── metrics.json       # Output metrics (generated, 159 bytes)
│   └── Structured JSON with pipeline results
│
└── run.log           # Execution logs (generated, ~1.4 KB)
    └── Timestamped logs of pipeline execution
```

### File Purposes

| File | Purpose | Type |
|------|---------|------|
| `run.py` | Main pipeline implementation | Source Code |
| `config.yaml` | Configuration parameters | Configuration |
| `data.csv` | Input OHLCV time-series data | Input Data |
| `requirements.txt` | Python package dependencies | Configuration |
| `Dockerfile` | Container build instructions | Infrastructure |
| `README.md` | Project documentation | Documentation |
| `metrics.json` | Pipeline output metrics | Output (Generated) |
| `run.log` | Execution logs | Output (Generated) |

## Error Handling

The pipeline implements comprehensive error handling for production reliability.

### Handled Error Scenarios

#### 1. Missing Configuration File
**Error:** Configuration file not found at specified path
```
FileNotFoundError: Config file not found: config.yaml
```
**Handling:** Pipeline exits with code 1, writes error metrics, logs full stack trace

#### 2. Invalid Configuration Structure
**Error:** YAML file missing required fields (seed, window, version)
```
ValueError: Missing required config field: seed
```
**Handling:** Validates all required fields, provides specific error message

#### 3. Invalid YAML Format
**Error:** Malformed YAML syntax
```
ValueError: Invalid YAML format: <yaml.YAMLError details>
```
**Handling:** Catches YAML parsing errors, provides descriptive message

#### 4. Missing Input CSV File
**Error:** Data file not found at specified path
```
FileNotFoundError: Data file not found: data.csv
```
**Handling:** Checks file existence before processing, exits gracefully

#### 5. Empty Dataset
**Error:** CSV file contains no data rows
```
ValueError: CSV file is empty
```
**Handling:** Validates non-empty dataframe after loading

#### 6. Invalid CSV Format
**Error:** Malformed CSV structure
```
ValueError: CSV file is empty or invalid
```
**Handling:** Catches pandas parsing errors, provides generic error message

#### 7. Missing Required Column
**Error:** CSV missing 'close' column
```
ValueError: CSV must contain 'close' column
```
**Handling:** Validates presence of required column after loading

#### 8. Invalid Data Types
**Error:** Non-numeric values in 'close' column
```
ValueError: 'close' column contains no valid numeric data
```
**Handling:** Attempts numeric conversion, validates successful conversion

### Error Handling Strategy

```
┌─────────────────┐
│  Error Occurs   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Log Error      │  ← Full stack trace to run.log
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Write Error     │  ← metrics.json with error details
│ Metrics         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Print to Stdout │  ← Error metrics JSON
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Exit Code 1     │  ← Non-zero exit for failure
└─────────────────┘
```

### Error Response Format

All errors produce consistent output:

1. **Log File**: Detailed error with stack trace
2. **Metrics File**: Structured error information
3. **Stdout**: Error metrics JSON
4. **Exit Code**: Non-zero (1)

**Example Error Metrics:**
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Data file not found: missing.csv"
}
```

### Production Benefits
- **Graceful Degradation**: Pipeline never crashes without output
- **Debugging Support**: Full stack traces in logs
- **Monitoring Integration**: Structured error metrics for alerting
- **User-Friendly**: Clear, actionable error messages

## Conclusion

This MLOps batch pipeline demonstrates production-ready machine learning operations through:

### Key Achievements

1. **Reproducibility**
   - Deterministic execution via configuration management
   - Fixed random seed for consistent results
   - Pinned dependencies for environment stability
   - Immutable Docker containers for deployment consistency

2. **Observability**
   - Comprehensive logging with timestamps and context
   - Structured metrics in JSON format for monitoring
   - Performance tracking via latency measurements
   - Complete audit trail for compliance

3. **Deployment Readiness**
   - Containerized with Docker for platform independence
   - One-command execution for CI/CD integration
   - No hardcoded paths for environment flexibility
   - Proper exit codes for orchestration systems

4. **Production Quality**
   - Modular code structure for maintainability
   - Comprehensive error handling for reliability
   - Input validation for data quality
   - Clean, documented, readable code

### Technical Highlights

- **Modular Architecture**: Separate functions for each pipeline stage
- **Configuration Management**: External YAML for all parameters
- **Error Handling**: Graceful failure with detailed error reporting
- **Logging**: Production-grade logging with multiple levels
- **Metrics**: Structured output for monitoring and analysis
- **Containerization**: Docker support for consistent deployment
- **Documentation**: Comprehensive README with examples

### Use Cases

This pipeline architecture is suitable for:
- Batch ML inference jobs
- Data processing pipelines
- Feature engineering workflows
- Model training pipelines
- ETL processes
- Scheduled analytics jobs

### Future Enhancements

Potential extensions for production deployment:
- Integration with cloud storage (S3, GCS)
- Database connectivity for input/output
- Model versioning and registry integration
- Distributed processing with Spark/Dask
- Real-time streaming variant
- A/B testing framework
- Model monitoring and drift detection

### Contact

For questions or issues, please refer to the repository documentation or contact the development team.

---

**Project Status:** ✅ Production-Ready & Submission-Ready

**Last Updated:** March 2024

**License:** MIT
