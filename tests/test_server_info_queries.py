from pgactivity import queries

# pg_stat_activity.state since PostgreSQL 9.2. Versions before that encode the
# same condition in current_query and are covered by the oldest / 9.1 queries.
SERVER_INFO_QUERIES = (
    "get_server_info_post_090200",
    "get_server_info_post_090400",
    "get_server_info_post_090600",
    "get_server_info_post_100000",
    "get_server_info_post_110000",
)

# Value documented for pg_stat_activity.state. The form without parentheses
# never matches, so the header's "idle in txn abrt" counter stays at 0.
ABORTED_STATE = "idle in transaction (aborted)"


def test_idle_in_transaction_aborted_state_literal():
    for name in SERVER_INFO_QUERIES:
        sql = queries.get(name)
        assert f"'{ABORTED_STATE}'" in sql, name
        assert "'idle in transaction aborted'" not in sql, name
