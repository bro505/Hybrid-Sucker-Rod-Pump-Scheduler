# Hybrid-Sucker-Rod-Pump-Scheduler

## Overview
An intelligent decision-support system designed to optimize the operation of Sucker Rod Pumps by maximizing solar energy usage and reducing diesel dependency using machine learning and safety constraints.

## Problem Statement
Sucker Rod Pumps consume significant energy and often rely heavily on diesel.
Operating pumps without considering solar availability and weather conditions leads to:
- Increased diesel consumption
- Mechanical stress on equipment
- Higher environmental impact

## Proposed Solution
The system combines:
- Astronomical sunrise and sunset calculations
- Machine Learning regression models to predict safe operating windows
- Deterministic safety constraints to ensure stable operation

The result is a daily recommended pump operation window that prioritizes solar energy while maintaining operational safety.

## System Architecture
- Machine Learning Models (Regression)
- FastAPI Backend for inference and validation
- Streamlit Dashboard for user interaction and visualization

## Machine Learning Approach
- Algorithm: HistGradientBoostingRegressor
- Library: scikit-learn
- Targets:
  - Start offset relative to sunrise
  - End offset relative to sunset
- Data split:
  - Training: 2021–2023
  - Validation: 2024
  - Testing: 2025

## Safety Constraints
- Operation starts after sunrise
- Operation ends before sunset
- Minimum runtime enforced
- Invalid inputs are rejected

## Tech Stack
- Python
- scikit-learn
- FastAPI
- Streamlit

## Project Status
This project was developed as part of a graduation project (Part B) and serves as a proof-of-concept decision-support system.

