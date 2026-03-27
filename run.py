#!/usr/bin/env python3
"""
MLOps Batch Pipeline - OHLCV Signal Generation
Production-ready batch job for computing trading signals from OHLCV data.
"""
import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, Any, Tuple

import numpy as np
import pandas as pd
import yaml


def setup_logging(log_file: str) -> logging.Logger:
    """Configure logging to file and console."""
    logger = logging.getLogger("mlops_pipeline")
    logger.setLevel(logging.INFO)
    
    # File handler
    fh = logging.FileHandler(log_file, mode='w')
    fh.setLevel(logging.INFO)
    
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.WARNING)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger


def load_config(config_path: str, logger: logging.Logger) -> Dict[str, Any]:
    """Load and validate YAML configuration."""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Validate required fields
        required_fields = ['seed', 'window', 'version']
        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required config field: {field}")
        
        logger.info(f"Config loaded successfully: seed={config['seed']}, window={config['window']}, version={config['version']}")
        return config
    
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {config_path}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML format: {e}")


def load_data(data_path: str, logger: logging.Logger) -> pd.DataFrame:
    """Load and validate CSV dataset."""
    try:
        # Try reading with default settings first
        df = pd.read_csv(data_path)
        
        # If we get a single column, the entire row is wrapped in quotes
        # Need to split by comma and assign proper column names
        if len(df.columns) == 1:
            # Split the single column by comma
            df = df.iloc[:, 0].str.split(',', expand=True)
            # Assign column names
            df.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume_btc', 'volume_usd']
            # Convert numeric columns
            numeric_cols = ['open', 'high', 'low', 'close', 'volume_btc', 'volume_usd']
            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        if df.empty:
            raise ValueError("CSV file is empty")
        
        if 'close' not in df.columns:
            raise ValueError("CSV must contain 'close' column")
        
        # Ensure close is numeric
        df['close'] = pd.to_numeric(df['close'], errors='coerce')
        
        # Check for conversion issues
        if df['close'].isna().all():
            raise ValueError("'close' column contains no valid numeric data")
        
        logger.info(f"Data loaded successfully: {len(df)} rows")
        return df
    
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file not found: {data_path}")
    except pd.errors.EmptyDataError:
        raise ValueError("CSV file is empty or invalid")
    except Exception as e:
        raise ValueError(f"Error loading CSV: {e}")


def compute_signal(df: pd.DataFrame, window: int, logger: logging.Logger) -> Tuple[pd.Series, pd.Series]:
    """Compute rolling mean and generate trading signal."""
    # Compute rolling mean
    rolling_mean = df['close'].rolling(window=window).mean()
    logger.info(f"Rolling mean computed with window={window}")
    
    # Generate signal: 1 if close > rolling_mean, else 0
    # NaN values in rolling_mean result in signal = 0
    signal = (df['close'] > rolling_mean).astype(int)
    signal = signal.fillna(0).astype(int)
    
    logger.info(f"Signal generated: {signal.sum()} positive signals out of {len(signal)} rows")
    
    return rolling_mean, signal


def compute_metrics(df: pd.DataFrame, signal: pd.Series, config: Dict[str, Any], latency_ms: float) -> Dict[str, Any]:
    """Compute pipeline metrics."""
    metrics = {
        "version": config['version'],
        "rows_processed": len(df),
        "metric": "signal_rate",
        "value": round(float(signal.mean()), 4),
        "latency_ms": int(latency_ms),
        "seed": config['seed'],
        "status": "success"
    }
    return metrics


def write_metrics(metrics: Dict[str, Any], output_path: str, logger: logging.Logger):
    """Write metrics to JSON file."""
    with open(output_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    logger.info(f"Metrics written to {output_path}")


def main():
    """Main pipeline execution."""
    parser = argparse.ArgumentParser(description='MLOps Batch Pipeline for OHLCV Signal Generation')
    parser.add_argument('--input', required=True, help='Input CSV file path')
    parser.add_argument('--config', required=True, help='Config YAML file path')
    parser.add_argument('--output', required=True, help='Output metrics JSON file path')
    parser.add_argument('--log-file', required=True, help='Log file path')
    
    args = parser.parse_args()
    
    # Start timer
    start_time = time.time()
    
    # Setup logging
    logger = setup_logging(args.log_file)
    logger.info("=" * 60)
    logger.info("MLOps Pipeline Started")
    logger.info("=" * 60)
    
    try:
        # Load config
        config = load_config(args.config, logger)
        
        # Set random seed for reproducibility
        np.random.seed(config['seed'])
        logger.info(f"Random seed set to {config['seed']} for deterministic execution")
        
        # Load data
        df = load_data(args.input, logger)
        
        # Compute signal
        rolling_mean, signal = compute_signal(df, config['window'], logger)
        
        # Calculate latency
        end_time = time.time()
        latency_ms = (end_time - start_time) * 1000
        
        # Compute metrics
        metrics = compute_metrics(df, signal, config, latency_ms)
        
        logger.info("=" * 60)
        logger.info("Metrics Summary:")
        logger.info(f"  Rows Processed: {metrics['rows_processed']}")
        logger.info(f"  Signal Rate: {metrics['value']:.4f}")
        logger.info(f"  Latency: {metrics['latency_ms']:.2f} ms")
        logger.info("=" * 60)
        
        # Write metrics
        write_metrics(metrics, args.output, logger)
        
        # Print to stdout
        print(json.dumps(metrics, indent=2))
        
        logger.info("Pipeline completed successfully")
        sys.exit(0)
    
    except Exception as e:
        # Calculate latency even on error
        end_time = time.time()
        latency_ms = (end_time - start_time) * 1000
        
        error_metrics = {
            "version": config.get('version', 'unknown') if 'config' in locals() else 'unknown',
            "status": "error",
            "error_message": str(e)
        }
        
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        logger.info("=" * 60)
        logger.info("Pipeline completed with errors")
        logger.info("=" * 60)
        
        # Write error metrics
        try:
            write_metrics(error_metrics, args.output, logger)
            print(json.dumps(error_metrics, indent=2))
        except Exception as write_error:
            logger.error(f"Failed to write error metrics: {write_error}")
            print(json.dumps(error_metrics, indent=2))
        
        sys.exit(1)


if __name__ == "__main__":
    main()
