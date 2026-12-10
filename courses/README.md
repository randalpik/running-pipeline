# Course lines

Each file here is a **reconstruction** of a race course, made to measure pace
along it from a GPS watch. None of them is an official or certified course
map, and none should be used as one.

## What a line is

- **Shape** comes from GPS recordings of the race: the median, at each step
  along the course, of where several runners' watches put them. It is the
  course as it was marked and run that day, good to a few metres, and it sits
  wherever on the road those runners ran.
- **Length** comes from the race's stated distance, not from the line: every
  line is scaled so its whole length is the official distance. Its own drawn
  length proves nothing about the course.
- **Start and finish** are placed from watch fixes at the start line and the
  finish, good to within about 20 m.

A line can therefore differ from the organiser's published map: in small ways
everywhere, and visibly where the course was laid differently on the day.

## Files

`index.csv` lists the courses: `event` (race name), `years` (blank = every
year; `2023`; `2023-2024`), `file`, `total_m`, `built_from` (the race day, or
`pooled first..last` for a line pooled over several years). A race is matched
by name and year; the narrowest matching range wins.

`<race>[-years].csv` is one course: `s_m` (distance along it, metres), `lat`,
`lon`. Position is linear in `s_m` between rows, so straight road needs only
two rows.

`departures/<runner>/<date>.csv` is where one runner left the marked course
for real in one race, such as a wrong turn or a missed loop: `leave_m` and
`rejoin_m` on the course file named in `course`, then the path run instead.
The course files never contain these. A runner's own course on the day is the
marked course with that runner's departures in place.

## Sources

Public race-day recordings on RideWithGPS (and, for a short stretch where
every watch failed, a route drawn there), and the repository owner's own
watch tracks. Boston, Nashville 2021 and the half-marathon and 10K lines
follow street geometry from OpenStreetMap (© OpenStreetMap contributors,
ODbL). The Seattle 2023 and 2024
lines also follow the organiser's published route on straight streets. No
recording is reproduced here: only the pooled line.

How lines are built, reviewed and stored: `docs/race-paces-reference.md` and
the docstring of `src/coros/course_lines.py`.
