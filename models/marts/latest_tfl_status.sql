with ranked_statuses as (
    select
        *,
        row_number() over (
            partition by line_id
            order by ingested_at desc
        ) as status_rank
    from {{ ref('stg_tfl_status') }}
)

select
    line_id,
    line_name,
    status_description,
    disruption_reason,
    ingested_at
from ranked_statuses
where status_rank = 1
