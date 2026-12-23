# Databricks notebook source
from pyspark.sql import functions as F

for dataset in ["liveboard", "stations", "weather"]:
    source = f"abfss://bronze@stsncbtfasdev26.dfs.core.windows.net/{dataset}/"
    checkpoint = f"/Volumes/sncb/bronze/checkpoints/{dataset}/"

    flux = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", checkpoint)
        .load(source)
        .select(
            "*",
            F.col("_metadata.file_path").alias("_source_file"),
            F.current_timestamp().alias("_ingested_at"),
        )
    )

    (
        flux.writeStream.option("checkpointLocation", checkpoint)
        .trigger(availableNow=True)
        .toTable(f"sncb.bronze.{dataset}")
        .awaitTermination()
    )
