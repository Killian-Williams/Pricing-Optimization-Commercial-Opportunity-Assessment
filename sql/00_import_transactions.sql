CREATE OR REPLACE TABLE raw_retail_transactions AS
SELECT * FROM read_csv(?, header=false, auto_detect=false, delim=',',
    quote='"', escape='"', columns={
    'source_sheet':'VARCHAR', 'invoice':'VARCHAR', 'stockcode':'VARCHAR',
    'description':'VARCHAR', 'quantity':'INTEGER', 'invoicedate':'TIMESTAMP',
    'price':'DECIMAL(18,6)', 'customer_id':'INTEGER', 'country':'VARCHAR'
});
