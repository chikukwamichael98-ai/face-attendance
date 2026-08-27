import React, {
  useState,
  useEffect,
  useMemo,
  useCallback,
} from "react";
import axios from "axios";

import {
  Box,
  CssBaseline,
  Container,
  Grid,
  Card,
  CardContent,
  CircularProgress,
  Alert,
  Button,
  Chip,
  Divider,
  Avatar,
  Paper,
  Typography,
  IconButton,
  Stack,
  LinearProgress,
  Tooltip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from "@mui/material";

import {
  ThemeProvider,
  createTheme,
  alpha,
} from "@mui/material/styles";

import {
  People,
  CheckCircle,
  HighlightOff,
  HelpOutlineOutlined,
  Percent,
  AccessTime,
  Brightness4,
  Brightness7,
  Refresh,
  CameraAlt,
  Memory,
  CloudDone,
  TrendingUp,
  Schedule,
  Face,
  ArrowUpward,
  ArrowDownward,
  MoreHoriz,
} from "@mui/icons-material";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as ReTooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  AreaChart,
  Area,
  Legend,
} from "recharts";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 12000,
});

/* =========================================================
   AUTO REFRESH
========================================================= */

function useAutoRefresh(fetcher, interval = 30000) {
  useEffect(() => {
    fetcher();

    const id = setInterval(fetcher, interval);

    return () => clearInterval(id);
  }, [fetcher, interval]);
}

/* =========================================================
   HELPERS
========================================================= */

const getStatusColor = (status) => {
  const value = String(status || "").toLowerCase();

  if (
    value.includes("online") ||
    value.includes("healthy") ||
    value.includes("active") ||
    value.includes("running") ||
    value === "present"
  ) {
    return "success";
  }

  if (
    value.includes("late") ||
    value.includes("warning") ||
    value.includes("pending")
  ) {
    return "warning";
  }

  if (
    value.includes("offline") ||
    value.includes("error") ||
    value.includes("failed") ||
    value === "absent"
  ) {
    return "error";
  }

  return "default";
};

const formatConfidence = (confidence) => {
  if (typeof confidence !== "number") {
    return confidence ?? "-";
  }

  const value = confidence <= 1
    ? confidence * 100
    : confidence;

  return `${value.toFixed(1)}%`;
};

/* =========================================================
   LOADING / EMPTY
========================================================= */

const Loading = ({ message = "Loading dashboard..." }) => (
  <Box
    sx={{
      minHeight: 420,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      gap: 2,
    }}
  >
    <CircularProgress size={38} thickness={4} />
    <Typography color="text.secondary">
      {message}
    </Typography>
  </Box>
);

const EmptyState = ({
  message = "No data available",
}) => (
  <Box
    sx={{
      minHeight: 180,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      color: "text.secondary",
      gap: 1,
    }}
  >
    <HelpOutlineOutlined sx={{ fontSize: 42, opacity: 0.5 }} />

    <Typography variant="body2">
      {message}
    </Typography>
  </Box>
);

/* =========================================================
   SECTION CARD
========================================================= */

function SectionCard({
  title,
  subtitle,
  children,
  action,
  sx = {},
}) {
  return (
    <Card
      elevation={0}
      sx={{
        height: "100%",
        borderRadius: 4,
        border: "1px solid",
        borderColor: "divider",
        backgroundColor: "background.paper",
        overflow: "hidden",
        ...sx,
      }}
    >
      <CardContent sx={{ p: 0 }}>
        <Box
          sx={{
            px: 3,
            pt: 2.5,
            pb: 2,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 2,
          }}
        >
          <Box>
            <Typography
              variant="h6"
              sx={{
                fontWeight: 800,
                letterSpacing: "-0.02em",
              }}
            >
              {title}
            </Typography>

            {subtitle && (
              <Typography
                variant="body2"
                color="text.secondary"
                sx={{ mt: 0.4 }}
              >
                {subtitle}
              </Typography>
            )}
          </Box>

          {action}
        </Box>

        <Divider />

        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      </CardContent>
    </Card>
  );
}

/* =========================================================
   KPI CARD
========================================================= */

function StatCard({
  title,
  value,
  icon: Icon,
  color = "primary",
  subtitle,
  trend,
}) {
  return (
    <Card
      elevation={0}
      sx={(theme) => ({
        height: "100%",
        minHeight: 155,
        borderRadius: 4,
        border: "1px solid",
        borderColor: "divider",
        position: "relative",
        overflow: "hidden",
        transition: "all .25s ease",

        "&:hover": {
          transform: "translateY(-4px)",
          boxShadow: `0 12px 35px ${alpha(
            theme.palette[color]?.main ||
              theme.palette.primary.main,
            0.14
          )}`,
          borderColor:
            theme.palette[color]?.main ||
            theme.palette.primary.main,
        },

        "&::before": {
          content: '""',
          position: "absolute",
          left: 0,
          top: 0,
          bottom: 0,
          width: 4,
          background:
            theme.palette[color]?.main ||
            theme.palette.primary.main,
        },
      })}
    >
      <CardContent sx={{ p: 2.5 }}>
        <Box
          sx={{
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
          }}
        >
          <Box>
            <Typography
              variant="body2"
              color="text.secondary"
              sx={{
                fontWeight: 700,
                letterSpacing: ".02em",
              }}
            >
              {title}
            </Typography>

            <Typography
              variant="h3"
              sx={{
                fontWeight: 900,
                mt: 1,
                letterSpacing: "-0.04em",
              }}
            >
              {value ?? "-"}
            </Typography>

            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ display: "block", mt: 0.8 }}
            >
              {subtitle}
            </Typography>
          </Box>

          <Avatar
            sx={(theme) => ({
              width: 48,
              height: 48,
              bgcolor: alpha(
                theme.palette[color]?.main ||
                  theme.palette.primary.main,
                0.12
              ),
              color:
                theme.palette[color]?.main ||
                theme.palette.primary.main,
            })}
          >
            <Icon />
          </Avatar>
        </Box>

        {trend !== undefined && trend !== null && (
          <Box sx={{ mt: 1.5 }}>
            <Chip
              size="small"
              icon={
                Number(trend) >= 0 ? (
                  <ArrowUpward />
                ) : (
                  <ArrowDownward />
                )
              }
              label={`${Math.abs(Number(trend))}%`}
              color={Number(trend) >= 0 ? "success" : "error"}
              variant="outlined"
              sx={{
                fontWeight: 700,
                height: 24,
              }}
            />
          </Box>
        )}
      </CardContent>
    </Card>
  );
}

/* =========================================================
   STATUS CARD
========================================================= */

function StatusCard({
  title,
  value,
  subtitle,
  icon: Icon = CloudDone,
}) {
  const statusColor = getStatusColor(value);

  return (
    <Card
      elevation={0}
      sx={{
        borderRadius: 4,
        border: "1px solid",
        borderColor: "divider",
      }}
    >
      <CardContent sx={{ p: 2.5 }}>
        <Stack
          direction="row"
          spacing={2}
          alignItems="center"
        >
          <Avatar
            sx={(theme) => ({
              bgcolor: alpha(
                theme.palette[statusColor]?.main ||
                  theme.palette.primary.main,
                0.12
              ),
              color:
                theme.palette[statusColor]?.main ||
                theme.palette.primary.main,
            })}
          >
            <Icon />
          </Avatar>

          <Box sx={{ minWidth: 0 }}>
            <Typography
              variant="body2"
              color="text.secondary"
              fontWeight={700}
            >
              {title}
            </Typography>

            <Stack
              direction="row"
              spacing={1}
              alignItems="center"
              sx={{ mt: 0.5 }}
            >
              <Typography
                variant="h6"
                fontWeight={800}
                noWrap
              >
                {value ?? "-"}
              </Typography>

              <Chip
                label={statusColor === "success" ? "Healthy" : "Check"}
                color={statusColor}
                size="small"
                sx={{ height: 22 }}
              />
            </Stack>

            {subtitle && (
              <Typography
                variant="caption"
                color="text.secondary"
              >
                {subtitle}
              </Typography>
            )}
          </Box>
        </Stack>
      </CardContent>
    </Card>
  );
}

/* =========================================================
   CHARTS
========================================================= */

function WeeklyLineChart({ data }) {
  if (!data || !data.length) {
    return <EmptyState message="No weekly attendance data" />;
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart
        data={data}
        margin={{
          top: 10,
          right: 10,
          left: -20,
          bottom: 5,
        }}
      >
        <CartesianGrid
          strokeDasharray="3 3"
          vertical={false}
          opacity={0.25}
        />

        <XAxis
          dataKey="day"
          axisLine={false}
          tickLine={false}
        />

        <YAxis
          axisLine={false}
          tickLine={false}
        />

        <ReTooltip
          contentStyle={{
            borderRadius: 12,
            border: "1px solid rgba(0,0,0,.08)",
          }}
        />

        <Legend />

        <Line
          type="monotone"
          dataKey="present"
          name="Present"
          stroke="#22c55e"
          strokeWidth={3}
          dot={{ r: 4 }}
          activeDot={{ r: 7 }}
        />

        <Line
          type="monotone"
          dataKey="absent"
          name="Absent"
          stroke="#ef4444"
          strokeWidth={3}
          dot={{ r: 4 }}
        />

        <Line
          type="monotone"
          dataKey="late"
          name="Late"
          stroke="#f59e0b"
          strokeWidth={3}
          dot={{ r: 4 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

function MonthlyBarChart({ data }) {
  if (!data || !data.length) {
    return <EmptyState message="No monthly attendance data" />;
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart
        data={data}
        margin={{
          top: 10,
          right: 10,
          left: -20,
          bottom: 5,
        }}
      >
        <CartesianGrid
          strokeDasharray="3 3"
          vertical={false}
          opacity={0.25}
        />

        <XAxis
          dataKey="month"
          axisLine={false}
          tickLine={false}
        />

        <YAxis
          axisLine={false}
          tickLine={false}
        />

        <ReTooltip />

        <Legend />

        <Bar
          dataKey="present"
          name="Present"
          fill="#2563eb"
          radius={[6, 6, 0, 0]}
          barSize={28}
        />

        <Bar
          dataKey="absent"
          name="Absent"
          fill="#ef4444"
          radius={[6, 6, 0, 0]}
          barSize={28}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}

function TrendAreaChart({ data }) {
  if (!data || !data.length) {
    return <EmptyState message="No attendance trend data" />;
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart
        data={data}
        margin={{
          top: 10,
          right: 10,
          left: -20,
          bottom: 5,
        }}
      >
        <defs>
          <linearGradient
            id="attendanceGradient"
            x1="0"
            y1="0"
            x2="0"
            y2="1"
          >
            <stop
              offset="5%"
              stopColor="#6366f1"
              stopOpacity={0.35}
            />

            <stop
              offset="95%"
              stopColor="#6366f1"
              stopOpacity={0}
            />
          </linearGradient>
        </defs>

        <CartesianGrid
          strokeDasharray="3 3"
          vertical={false}
          opacity={0.25}
        />

        <XAxis
          dataKey="date"
          axisLine={false}
          tickLine={false}
        />

        <YAxis
          axisLine={false}
          tickLine={false}
        />

        <ReTooltip />

        <Area
          type="monotone"
          dataKey="attendance_percentage"
          name="Attendance %"
          stroke="#6366f1"
          strokeWidth={3}
          fill="url(#attendanceGradient)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

/* =========================================================
   RECENT ACTIVITY
========================================================= */

function RecentActivityTable({ rows }) {
  if (!rows || !rows.length) {
    return <EmptyState message="No recent activity" />;
  }

  return (
    <TableContainer>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell sx={{ fontWeight: 800 }}>
              Employee
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Time
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Status
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Confidence
            </TableCell>
          </TableRow>
        </TableHead>

        <TableBody>
          {rows.slice(0, 8).map((r, idx) => {
            const name =
              r.employee_name ||
              r.name ||
              r.employee ||
              "Unknown";

            const status = r.status || "-";

            return (
              <TableRow
                key={idx}
                hover
                sx={{
                  "&:last-child td": {
                    borderBottom: 0,
                  },
                }}
              >
                <TableCell>
                  <Stack
                    direction="row"
                    spacing={1.5}
                    alignItems="center"
                  >
                    <Avatar
                      sx={{
                        width: 34,
                        height: 34,
                        bgcolor: "primary.main",
                        fontSize: 14,
                        fontWeight: 800,
                      }}
                    >
                      {name.charAt(0).toUpperCase()}
                    </Avatar>

                    <Typography
                      variant="body2"
                      fontWeight={700}
                    >
                      {name}
                    </Typography>
                  </Stack>
                </TableCell>

                <TableCell>
                  <Typography
                    variant="body2"
                    color="text.secondary"
                  >
                    {r.time ||
                      r.timestamp ||
                      "-"}
                  </Typography>
                </TableCell>

                <TableCell>
                  <Chip
                    size="small"
                    label={status}
                    color={getStatusColor(status)}
                    sx={{
                      textTransform: "capitalize",
                      fontWeight: 700,
                    }}
                  />
                </TableCell>

                <TableCell>
                  <Typography
                    variant="body2"
                    fontWeight={700}
                  >
                    {formatConfidence(
                      r.confidence
                    )}
                  </Typography>
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

/* =========================================================
   ATTENDANCE LOGS
========================================================= */

function AttendanceLogsTable({ rows }) {
  if (!rows || !rows.length) {
    return <EmptyState message="No attendance logs" />;
  }

  return (
    <TableContainer>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell sx={{ fontWeight: 800 }}>
              Employee ID
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Timestamp
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Action
            </TableCell>

            <TableCell sx={{ fontWeight: 800 }}>
              Device
            </TableCell>
          </TableRow>
        </TableHead>

        <TableBody>
          {rows.slice(0, 8).map((r, idx) => (
            <TableRow
              key={idx}
              hover
              sx={{
                "&:last-child td": {
                  borderBottom: 0,
                },
              }}
            >
              <TableCell>
                <Typography
                  variant="body2"
                  fontWeight={700}
                >
                  {r.employee_id ||
                    r.id ||
                    "-"}
                </Typography>
              </TableCell>

              <TableCell>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  {r.timestamp || "-"}
                </Typography>
              </TableCell>

              <TableCell>
                <Chip
                  label={r.action || "-"}
                  size="small"
                  color="primary"
                  variant="outlined"
                  sx={{ fontWeight: 700 }}
                />
              </TableCell>

              <TableCell>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  {r.device || "-"}
                </Typography>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

/* =========================================================
   PAGE HEADER
========================================================= */

function PageHeader({
  userName = "Admin",
  now,
  summary,
  onRefresh,
  dark,
  setDark,
  loading,
}) {
  return (
    <Box
      sx={{
        mb: 4,
        display: "flex",
        justifyContent: "space-between",
        alignItems: {
          xs: "flex-start",
          md: "center",
        },
        flexDirection: {
          xs: "column",
          md: "row",
        },
        gap: 3,
      }}
    >
      <Box>
        <Typography
          variant="overline"
          color="primary"
          fontWeight={800}
          letterSpacing=".12em"
        >
          ATTENDANCE MANAGEMENT
        </Typography>

        <Typography
          variant="h3"
          sx={{
            fontWeight: 900,
            letterSpacing: "-0.045em",
            mt: 0.2,
          }}
        >
          Welcome back, {userName}
        </Typography>

        <Typography
          variant="body1"
          color="text.secondary"
          sx={{ mt: 0.8 }}
        >
          Monitor attendance, recognition and
          system health from one place.
        </Typography>

        <Stack
          direction="row"
          spacing={1}
          flexWrap="wrap"
          sx={{ mt: 2 }}
        >
          <Chip
            icon={<Schedule />}
            label={
              now
                ? now.toLocaleString()
                : "-"
            }
            variant="outlined"
            size="small"
          />

          <Chip
            icon={<CheckCircle />}
            label={`Present ${
              summary?.present ?? "-"
            }`}
            color="success"
            variant="outlined"
            size="small"
          />

          <Chip
            icon={<AccessTime />}
            label={`Late ${
              summary?.late ?? "-"
            }`}
            color="warning"
            variant="outlined"
            size="small"
          />
        </Stack>
      </Box>

      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
      >
        <Tooltip title="Refresh dashboard">
          <span>
            <IconButton
              onClick={onRefresh}
              disabled={loading}
              sx={{
                border: "1px solid",
                borderColor: "divider",
                borderRadius: 2,
              }}
            >
              <Refresh
                sx={{
                  animation: loading
                    ? "spin 1s linear infinite"
                    : "none",
                  "@keyframes spin": {
                    from: {
                      transform: "rotate(0deg)",
                    },
                    to: {
                      transform: "rotate(360deg)",
                    },
                  },
                }}
              />
            </IconButton>
          </span>
        </Tooltip>

        <Tooltip title="Toggle theme">
          <IconButton
            onClick={() =>
              setDark((value) => !value)
            }
            sx={{
              border: "1px solid",
              borderColor: "divider",
              borderRadius: 2,
            }}
          >
            {dark ? (
              <Brightness7 />
            ) : (
              <Brightness4 />
            )}
          </IconButton>
        </Tooltip>

        <Button
          variant="contained"
          startIcon={<Refresh />}
          onClick={onRefresh}
          disabled={loading}
          sx={{
            borderRadius: 2.5,
            px: 2.5,
            py: 1.2,
            fontWeight: 800,
            textTransform: "none",
            boxShadow: "none",
          }}
        >
          Refresh
        </Button>
      </Stack>
    </Box>
  );
}

/* =========================================================
   MAIN DASHBOARD
========================================================= */

export default function Dashboard() {
  const [dark, setDark] = useState(true);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState(null);
  const [now, setNow] = useState(
    new Date()
  );

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode: dark ? "dark" : "light",

          primary: {
            main: "#6366f1",
          },

          secondary: {
            main: "#8b5cf6",
          },

          success: {
            main: "#22c55e",
          },

          warning: {
            main: "#f59e0b",
          },

          error: {
            main: "#ef4444",
          },

          background: dark
            ? {
                default: "#0b0f19",
                paper: "#111827",
              }
            : {
                default: "#f6f8fc",
                paper: "#ffffff",
              },
        },

        typography: {
          fontFamily:
            '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        },

        shape: {
          borderRadius: 14,
        },

        components: {
          MuiButton: {
            styleOverrides: {
              root: {
                textTransform: "none",
              },
            },
          },

          MuiTableCell: {
            styleOverrides: {
              root: {
                borderColor: dark
                  ? "rgba(255,255,255,.07)"
                  : "rgba(0,0,0,.07)",
              },
            },
          },
        },
      }),
    [dark]
  );

  const fetchStats = useCallback(
    async () => {
      setLoading(true);
      setError(null);

      try {
        const res = await api.get(
          "/dashboard/statistics"
        );

        setStats(
          res.data?.data ?? null
        );
      } catch (err) {
        setError(
          err?.message ||
            "Failed to fetch dashboard statistics"
        );
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useAutoRefresh(
    fetchStats,
    30000
  );

  useEffect(() => {
    const timer = setInterval(() => {
      setNow(new Date());
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  /* ---------------------------------------------------------
     DATA
  --------------------------------------------------------- */

  const summary = stats?.summary ?? {};
  const today = stats?.today ?? {};
  const weekly =
    stats?.weekly?.days ||
    stats?.weekly ||
    [];

  const monthly = stats?.monthly ?? {};
  const recent =
    stats?.recent_activity ?? [];
  const logs =
    stats?.latest_logs ?? [];

  /* ---------------------------------------------------------
     MONTHLY DATA
  --------------------------------------------------------- */

  const monthlyChartData = useMemo(() => {
    if (!monthly.year && !monthly.month) {
      return [];
    }

    return [
      {
        month: `${monthly.year ?? ""}-${String(
          monthly.month ?? ""
        ).padStart(2, "0")}`,

        present:
          monthly.present ?? 0,

        absent:
          monthly.absent ?? 0,
      },
    ];
  }, [monthly]);

  const trendData = useMemo(() => {
    if (
      !monthly.year ||
      !monthly.month
    ) {
      return [];
    }

    return [
      {
        date: `${monthly.year}-${String(
          monthly.month
        ).padStart(2, "0")}`,

        attendance_percentage:
          monthly.attendance_percentage ??
          0,
      },
    ];
  }, [monthly]);

  /* =========================================================
     RENDER
  ========================================================= */

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />

      <Box
        sx={{
          minHeight: "100vh",
          backgroundColor:
            "background.default",
          py: {
            xs: 2,
            md: 4,
          },
        }}
      >
        <Container
          maxWidth="xl"
          sx={{
            px: {
              xs: 2,
              md: 3,
            },
          }}
        >
          {error && (
            <Alert
              severity="error"
              sx={{
                mb: 3,
                borderRadius: 3,
              }}
              action={
                <Button
                  color="inherit"
                  size="small"
                  onClick={fetchStats}
                >
                  Retry
                </Button>
              }
            >
              {error}
            </Alert>
          )}

          {loading && !stats ? (
            <Loading />
          ) : !stats ? (
            <EmptyState message="No dashboard data returned from API" />
          ) : (
            <>
              {/* HEADER */}

              <PageHeader
                now={now}
                summary={today}
                onRefresh={fetchStats}
                dark={dark}
                setDark={setDark}
                loading={loading}
              />

              {/* KPI SECTION */}

              <Grid
                container
                spacing={2}
                sx={{ mb: 3 }}
              >
                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Total Employees"
                    value={
                      summary.total_employees ??
                      "-"
                    }
                    icon={People}
                    color="primary"
                    subtitle="Registered employees"
                  />
                </Grid>

                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Present Today"
                    value={
                      today.present ?? "-"
                    }
                    icon={CheckCircle}
                    color="success"
                    subtitle="Checked in today"
                  />
                </Grid>

                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Absent Today"
                    value={
                      today.absent ?? "-"
                    }
                    icon={HighlightOff}
                    color="error"
                    subtitle="No attendance"
                  />
                </Grid>

                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Late Employees"
                    value={
                      today.late ?? "-"
                    }
                    icon={AccessTime}
                    color="warning"
                    subtitle="Late check-ins"
                  />
                </Grid>

                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Attendance Rate"
                    value={
                      today.attendance_percentage !==
                      undefined
                        ? `${today.attendance_percentage}%`
                        : "-"
                    }
                    icon={Percent}
                    color="secondary"
                    subtitle="Today's attendance"
                  />
                </Grid>

                <Grid item xs={12} sm={6} md={4} lg={2}>
                  <StatCard
                    title="Recognition"
                    value={
                      summary.recognition_accuracy ??
                      "-"
                    }
                    icon={Face}
                    color="primary"
                    subtitle="AI recognition accuracy"
                  />
                </Grid>
              </Grid>

              {/* MAIN ANALYTICS */}

              <Grid
                container
                spacing={3}
              >
                <Grid
                  item
                  xs={12}
                  lg={8}
                >
                  <SectionCard
                    title="Weekly Attendance"
                    subtitle="Attendance activity over the last week"
                    action={
                      <Chip
                        icon={<TrendingUp />}
                        label="Live"
                        color="success"
                        size="small"
                      />
                    }
                  >
                    <WeeklyLineChart
                      data={weekly}
                    />
                  </SectionCard>
                </Grid>

                {/* SYSTEM HEALTH */}

                <Grid
                  item
                  xs={12}
                  lg={4}
                >
                  <SectionCard
                    title="System Health"
                    subtitle="Current infrastructure status"
                  >
                    <Stack spacing={2}>
                      <StatusCard
                        title="Camera Status"
                        value={
                          summary.camera_status ??
                          "-"
                        }
                        subtitle="Camera service"
                        icon={CameraAlt}
                      />

                      <StatusCard
                        title="System Status"
                        value={
                          summary.system_status ??
                          "-"
                        }
                        subtitle="Backend / API"
                        icon={CloudDone}
                      />

                      <StatusCard
                        title="AI Recognition"
                        value={
                          summary.model_status ??
                          summary.recognition_status ??
                          "-"
                        }
                        subtitle="Recognition model"
                        icon={Memory}
                      />
                    </Stack>
                  </SectionCard>
                </Grid>

                {/* MONTHLY */}

                <Grid
                  item
                  xs={12}
                  md={6}
                >
                  <SectionCard
                    title="Monthly Summary"
                    subtitle="Present versus absent attendance"
                  >
                    <MonthlyBarChart
                      data={
                        monthlyChartData
                      }
                    />
                  </SectionCard>
                </Grid>

                {/* TREND */}

                <Grid
                  item
                  xs={12}
                  md={6}
                >
                  <SectionCard
                    title="Attendance Trend"
                    subtitle="Overall attendance percentage"
                  >
                    <TrendAreaChart
                      data={trendData}
                    />
                  </SectionCard>
                </Grid>

                {/* TODAY'S SUMMARY */}

                <Grid
                  item
                  xs={12}
                >
                  <Card
                    elevation={0}
                    sx={(theme) => ({
                      borderRadius: 4,
                      border: "1px solid",
                      borderColor:
                        "divider",
                      background:
                        dark
                          ? "linear-gradient(135deg, #151b2b, #101522)"
                          : "linear-gradient(135deg, #ffffff, #f5f7ff)",
                    })}
                  >
                    <CardContent
                      sx={{ p: 3 }}
                    >
                      <Grid
                        container
                        spacing={3}
                        alignItems="center"
                      >
                        <Grid
                          item
                          xs={12}
                          md={4}
                        >
                          <Typography
                            variant="h6"
                            fontWeight={800}
                          >
                            Today's Attendance
                          </Typography>

                          <Typography
                            variant="body2"
                            color="text.secondary"
                            sx={{ mt: 0.5 }}
                          >
                            Current attendance
                            performance
                          </Typography>
                        </Grid>

                        <Grid
                          item
                          xs={12}
                          md={8}
                        >
                          <Box>
                            <Box
                              sx={{
                                display:
                                  "flex",
                                justifyContent:
                                  "space-between",
                                mb: 1,
                              }}
                            >
                              <Typography
                                variant="body2"
                                fontWeight={700}
                              >
                                Attendance rate
                              </Typography>

                              <Typography
                                variant="body2"
                                fontWeight={800}
                              >
                                {today.attendance_percentage ??
                                  0}
                                %
                              </Typography>
                            </Box>

                            <LinearProgress
                              variant="determinate"
                              value={Math.min(
                                Number(
                                  today.attendance_percentage ??
                                    0
                                ),
                                100
                              )}
                              sx={{
                                height: 10,
                                borderRadius: 5,
                                backgroundColor:
                                  dark
                                    ? "rgba(255,255,255,.08)"
                                    : "rgba(0,0,0,.06)",

                                "& .MuiLinearProgress-bar":
                                  {
                                    borderRadius: 5,
                                    background:
                                      "linear-gradient(90deg,#6366f1,#8b5cf6)",
                                  },
                              }}
                            />
                          </Box>
                        </Grid>
                      </Grid>
                    </CardContent>
                  </Card>
                </Grid>

                {/* RECENT ACTIVITY */}

                <Grid
                  item
                  xs={12}
                  lg={6}
                >
                  <SectionCard
                    title="Recent Activity"
                    subtitle="Latest recognition and attendance events"
                    action={
                      <IconButton size="small">
                        <MoreHoriz />
                      </IconButton>
                    }
                  >
                    <RecentActivityTable
                      rows={recent}
                    />
                  </SectionCard>
                </Grid>

                {/* ATTENDANCE LOGS */}

                <Grid
                  item
                  xs={12}
                  lg={6}
                >
                  <SectionCard
                    title="Attendance Logs"
                    subtitle="Latest recorded attendance events"
                    action={
                      <IconButton size="small">
                        <MoreHoriz />
                      </IconButton>
                    }
                  >
                    <AttendanceLogsTable
                      rows={logs}
                    />
                  </SectionCard>
                </Grid>
              </Grid>

              {/* FOOTER */}

              <Box
                sx={{
                  py: 4,
                  textAlign: "center",
                }}
              >
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Dashboard automatically refreshes
                  every 30 seconds
                </Typography>
              </Box>
            </>
          )}
        </Container>
      </Box>
    </ThemeProvider>
  );
}