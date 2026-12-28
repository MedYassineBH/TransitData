WITH selected_day AS (
                SELECT
                    CAST(strptime(?, '%Y%m%d') AS DATE) AS service_date
            ),

            regular_services AS (
                SELECT c.service_id
                FROM calendar AS c
                CROSS JOIN selected_day AS d
                WHERE d.service_date BETWEEN
                    CAST(strptime(c.start_date, '%Y%m%d') AS DATE)
                    AND CAST(strptime(c.end_date, '%Y%m%d') AS DATE)
                AND CASE isodow(d.service_date)
                    WHEN 1 THEN c.monday
                    WHEN 2 THEN c.tuesday
                    WHEN 3 THEN c.wednesday
                    WHEN 4 THEN c.thursday
                    WHEN 5 THEN c.friday
                    WHEN 6 THEN c.saturday
                    WHEN 7 THEN c.sunday
                END = '1'
            ),

            candidate_services AS (
                SELECT service_id
                FROM regular_services

                UNION

                SELECT service_id
                FROM calendar_dates
                WHERE date = ? AND exception_type = '1'
            ),

            active_services AS (
                SELECT service_id
                FROM candidate_services

                EXCEPT

                SELECT service_id
                FROM calendar_dates
                WHERE date = ? AND exception_type = '2'
            )

                        SELECT
                r.route_id,
                r.route_short_name,
                COUNT(*) AS trip_count
            FROM trips AS t
            INNER JOIN active_services AS s
                ON t.service_id = s.service_id
            INNER JOIN routes AS r
                ON t.route_id = r.route_id
            GROUP BY
                r.route_id,
                r.route_short_name
            ORDER BY
                trip_count DESC,
                r.route_id