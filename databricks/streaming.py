# Databricks notebook source
from pyspark.sql import functions as F

source = "abfss://bronze@stsncbtfasdev26.dfs.core.windows.net/liveboard/"
checkpoint = "/Volumes/sncb/bronze/checkpoints/liveboard/"

flux = (
    spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", checkpoint)  # où mémoriser le schéma déduit
    .load(source)
    .select(
        "*",
        F.col("_metadata.file_path").alias("_source_file"),
        F.current_timestamp().alias("_ingested_at"),
    )
)

# COMMAND ----------

(
    flux.writeStream.option(
        "checkpointLocation", checkpoint
    )  # où noter les fichiers déjà lus
    .trigger(availableNow=True)
    .toTable("sncb.bronze.liveboard")
    .awaitTermination()
)
