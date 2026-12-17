Title: AWS Glue Developer Guide
Skill: AWS Glue
URL: https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html

## Overview
AWS Glue is a serverless data integration and ETL service on Amazon Web Services. It discovers data schemas automatically, stores metadata in the AWS Glue Data Catalog, and runs distributed Apache Spark or Python Shell ETL jobs without provisioning servers.

## How to Learn AWS Glue Step by Step
1. Start with prerequisites: learn Python fundamentals, SQL queries, and Amazon S3 object storage concepts (buckets, prefixes, Parquet/CSV formats, and IAM roles).
2. Understand the AWS Glue Data Catalog: databases, tables, and Glue Crawlers that infer schemas from Amazon S3 datasets.
3. Learn Glue ETL Jobs using PySpark and AWS Glue DynamicFrames (`GlueContext`, `create_dynamic_frame`, `ResolveChoice`, and writing partitioned Parquet output back to S3).
4. Practice orchestration with Glue Workflows, Triggers, and AWS Glue Studio visual pipelines.
5. Study job bookmarking, Data Processing Units (DPUs), and monitoring via Amazon CloudWatch Logs.

## Practical Example Pattern
A standard AWS Glue pipeline crawls raw JSON or CSV files in an S3 landing bucket, catalogs the table in the Glue Data Catalog, transforms and deduplicates columns with a PySpark Glue job, and writes Snappy-compressed Parquet files to an S3 curated zone for Amazon Athena or Amazon Redshift queries.
