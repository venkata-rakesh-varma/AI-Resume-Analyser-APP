Title: Apache Spark & PySpark Study Guide
Skill: Apache Spark
URL: https://spark.apache.org/docs/latest/api/python/getting_started/index.html

## Overview
Apache Spark is a unified distributed analytics engine for large-scale data processing, supporting batch ETL, Spark SQL, streaming, and machine learning across clusters.

## Prerequisites: What to Study Before Learning Apache Spark
1. Python or Scala fundamentals: functions, lambda expressions, iterators, dictionaries, and exception handling (PySpark is the most common entry point).
2. SQL and relational data modeling: SELECT, WHERE, GROUP BY, JOIN types, window functions, and aggregations, because Spark SQL and DataFrames rely heavily on relational operations.
3. Data formats and storage basics: CSV, JSON, Apache Parquet, partitioning, and columnar compression.
4. Basic Linux command line and distributed computing concepts: understanding master/worker nodes, partitions, memory vs disk I/O, and why shuffles are expensive.

## Core Concepts to Learn Next
- SparkSession, DataFrames, and lazy evaluation (transformations vs actions).
- Narrow vs wide transformations (filter/select vs groupBy/join shuffles).
- Spark SQL temporary views, User-Defined Functions (UDFs), caching, and broadcast joins.
- Reading execution plans with `.explain()` and tuning shuffle partitions.
