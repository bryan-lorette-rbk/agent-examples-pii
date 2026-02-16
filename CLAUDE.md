# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PII Agent — a Python project for detecting and handling personally identifiable information (PII). Currently in early initialization stage.

## Environment

- **Python**: 3.12 (managed via uv)
- **Package manager**: uv
- **Virtual environment**: `.venv/` (no dependencies installed yet)

## Project Structure

- `data/model.py` — placeholder for data models
- `data/sample-pii-data.csv` — 30 rows of sample PII data with fields: SSN-like id, gender, birthdate, maiden_name, lname, fname, address, city, state, zip, phone, email, cc_type, cc_number, cc_cvc, cc_expiredate

## Setup

```bash
uv venv
source .venv/bin/activate
# uv pip install -r requirements.txt  (when dependencies are defined)
```
