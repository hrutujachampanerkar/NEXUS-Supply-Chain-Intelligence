SELECT DISTINCT
    supplier_node_id,
    supplier_node_name,
    department,
    primary_market,
    countries_served,
    provenance
FROM {{ source('nexus_raw', 'supplier_scorecard') }}
