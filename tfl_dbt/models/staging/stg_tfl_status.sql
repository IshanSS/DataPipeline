with source as (
    select *
    from {{ source('tfl', 'raw_tfl_status') }}
),

cleaned as (
    select
        lower(replace(trim(line_name), ' ', '_')) as line_id,
        trim(line_name) as line_name,
        trim(status_description) as status_description,
        nullif(trim(disruption_reason), '') as disruption_reason,
        cast(ingested_at as timestamptz) as ingested_at
    from source
    where line_name is not null
)

select *
from cleaned
