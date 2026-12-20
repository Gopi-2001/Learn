# Platform Architecture Overview

## Services

The platform has three main services: the API gateway written in Go, ledger-core written in Java, and the insights-pipeline written in Python.

## Data and messaging

The primary database is PostgreSQL 15. Services communicate through Apache Kafka.

## Regions

The primary cloud region is us-east-1. The failover region is eu-west-1 with a recovery time objective of 30 minutes.

