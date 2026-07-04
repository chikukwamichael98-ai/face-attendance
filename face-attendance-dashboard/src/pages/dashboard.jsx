import React, {
  useState,
  useEffect,
  useMemo,
  useCallback
} from "react";
import axios from 'axios';
import {
  Box,
  CssBaseline,
  AppBar,
  Toolbar,
  IconButton,
  Typography,
  Drawer,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Divider,
  Container,
  Grid,
  Card,
  CardContent,
  CircularProgress,
  Alert,
  Switch,
  Tooltip,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
} from '@mui/material';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import {
People,
CheckCircle,
HighlightOff,
HelpOutlineOutlined,
Percent,
AccessTime,
Menu as MenuIcon,
Brightness4,
Brightness7,
Refresh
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
} from 'recharts';

const drawerWidth = 260;

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  timeout: 12000,
});

function useAutoRefresh(fetcher, interval = 30000) {
  useEffect(() => {
    fetcher();
    const id = setInterval(fetcher, interval);
    return () => clearInterval(id);
  }, [fetcher, interval]);
}

/* Reusable stat card */
function StatCard({ title, value, icon: Icon, color = 'primary', subtitle }) {
  return (
    <Card
      elevation={3}
      sx={{
        borderRadius: 2,
        display: 'flex',
        alignItems: 'center',
        p: 1,
        minHeight: 110,
        boxShadow: '0 6px 20px rgba(0,0,0,0.08)',
      }}
    >
      <Box sx={{ p: 2, bgcolor: `${color}.main`, color: '#fff', borderRadius: 1, mr: 2 }}>
        <Icon fontSize="large" />
      </Box>
      <CardContent sx={{ flex: 1 }}>
        <Typography variant="subtitle2" color="textSecondary">
          {title}
        </Typography>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>
          {value ?? '-'}
        </Typography>
        {subtitle && (
          <Typography variant="caption" color="textSecondary">
            {subtitle}
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}

/* Small helpers */
const Loading = ({ message = 'Loading...' }) => (
  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
    <CircularProgress size={24} />
    <Typography>{message}</Typography>
  </Box>
);

const EmptyState = ({ message = 'No data available' }) => (
  <Box sx={{ p: 4, textAlign: 'center', color: 'text.secondary' }}>
    <HelpOutlineOutlined fontSize="large" />
    <Typography sx={{ mt: 1 }}>{message}</Typography>
  </Box>
);

/* Charts */
function WeeklyLineChart({ data }) {
  if (!data || !data.length) return <EmptyState message="No weekly data" />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="day" />
        <YAxis />
        <ReTooltip />
        <Legend />
        <Line type="monotone" dataKey="present" stroke="#4caf50" strokeWidth={2} dot />
        <Line type="monotone" dataKey="absent" stroke="#f44336" strokeWidth={2} dot />
        <Line type="monotone" dataKey="late" stroke="#ff9800" strokeWidth={2} dot />
      </LineChart>
    </ResponsiveContainer>
  );
}

function MonthlyBarChart({ data }) {
  if (!data || !data.length) return <EmptyState message="No monthly data" />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="month" />
        <YAxis />
        <ReTooltip />
        <Legend />
        <Bar dataKey="present" fill="#1976d2" />
        <Bar dataKey="absent" fill="#d32f2f" />
      </BarChart>
    </ResponsiveContainer>
  );
}

function TrendAreaChart({ data }) {
  if (!data || !data.length) return <EmptyState message="No trend data" />;
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="colorAtt" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#2196f3" stopOpacity={0.8} />
            <stop offset="95%" stopColor="#2196f3" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="date" />
        <YAxis />
        <ReTooltip />
        <Area type="monotone" dataKey="attendance_percentage" stroke="#2196f3" fillOpacity={1} fill="url(#colorAtt)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

/* Tables */
function RecentActivityTable({ rows }) {
  if (!rows || !rows.length) return <EmptyState message="No recent activity" />;
  return (
    <TableContainer component={Paper} variant="outlined">
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Time</TableCell>
            <TableCell>Employee</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Confidence</TableCell>
            <TableCell>Notes</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r, idx) => (
            <TableRow key={idx}>
              <TableCell>{r.time ?? r.timestamp ?? '-'}</TableCell>
              <TableCell>
                {r.employee_name ?? r.name ?? r.employee ?? "Unknown"}
                </TableCell>
                
            <TableCell>
                <Typography color={r.status === 'present' ? 'green' : r.status === 'late' ? 'orange' : 'error'}>
                  {r.status ?? '-'}
                </Typography>
              </TableCell>
              <TableCell>{typeof r.confidence === 'number' ? `${(r.confidence * 100).toFixed(1)}%` : r.confidence ?? '-'}</TableCell>
              <TableCell>{r.notes ?? '-'}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

function AttendanceLogsTable({ rows }) {
  if (!rows || !rows.length) return <EmptyState message="No attendance logs" />;
  return (
    <TableContainer component={Paper} variant="outlined">
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Timestamp</TableCell>
            <TableCell>Employee ID</TableCell>
            <TableCell>Action</TableCell>
            <TableCell>Device</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r, idx) => (
            <TableRow key={idx}>
              <TableCell>{r.timestamp ?? '-'}</TableCell>
              <TableCell>{r.employee_id ?? r.id ?? '-'}</TableCell>
              <TableCell>{r.action ?? '-'}</TableCell>
              <TableCell>{r.device ?? '-'}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

/* Sidebar and Topbar inside file for single-file component approach */
function SidebarContent() {
  const menu = [
    { label: 'Dashboard', icon: <People /> },
    { label: 'Attendance', icon: <CheckCircle /> },
    { label: 'Employees', icon: <People /> },
    { label: 'Logs', icon: <AccessTime /> },
    { label: 'Settings', icon: <HelpOutlineOutlined /> },
  ];
  return (
    <Box sx={{ width: drawerWidth, p: 2 }}>
      <Typography variant="h6" sx={{ mb: 2 }}>
        Face Attendance
      </Typography>
      <Divider sx={{ mb: 2 }} />
      <List>
        {menu.map((m) => (
          <ListItem button key={m.label}>
            <ListItemIcon>{m.icon}</ListItemIcon>
            <ListItemText primary={m.label} />
          </ListItem>
        ))}
      </List>
      <Box sx={{ mt: 2 }}>
        <Typography variant="caption" color="textSecondary">
          Enterprise Dashboard
        </Typography>
      </Box>
    </Box>
  );
}

export default function Dashboard() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dark, setDark] = useState(true);

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode: dark ? 'dark' : 'light',
          primary: { main: '#1976d2' },
          secondary: { main: '#9c27b0' },
        },
      }),
    [dark]
  );

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState(null);

  const fetchStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get('/dashboard/statistics');
      // Expecting res.data.data...
      setStats(res.data?.data ?? null);
      setLoading(false);
    } catch (err) {
      setError(err?.message || 'Failed to fetch statistics');
      setLoading(false);
    }
  }, []);

  useAutoRefresh(fetchStats, 30000);

  useEffect(() => {
    // initial fetch handled by useAutoRefresh but keep for clarity
    if (!stats && !loading) fetchStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleDrawerToggle = () => {
    setMobileOpen((prev) => !prev);
  };

  // Derive metrics safely
  const summary = stats?.summary ?? {};
  const today = stats?.today ?? {};
  const weekly = stats?.weekly ?? [];
  const monthly = stats?.monthly ?? [];
  const recent = stats?.recent_activity ?? [];
  const logs = stats?.latest_logs ?? [];

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Box sx={{ display: 'flex', minHeight: '100vh' }}>
        <AppBar position="fixed" elevation={1} color="default" sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
          <Toolbar>
            <IconButton color="inherit" edge="start" onClick={handleDrawerToggle} sx={{ mr: 2, display: { md: 'none' } }}>
              <MenuIcon />
            </IconButton>
            <Typography variant="h6" sx={{ flexGrow: 1 }}>
              Attendance Dashboard
            </Typography>
            <Tooltip title="Refresh now">
              <IconButton
                onClick={() => {
                  fetchStats();
                }}
                sx={{ mr: 1 }}
              >
                <Refresh />
              </IconButton>
            </Tooltip>
            <Tooltip title="Toggle dark / light">
              <IconButton onClick={() => setDark((d) => !d)} color="inherit">
                {dark ? <Brightness7 /> : <Brightness4 />}
              </IconButton>
            </Tooltip>
          </Toolbar>
        </AppBar>

        {/* Permanent drawer on md+ */}
        <Box component="nav" sx={{ width: { md: drawerWidth }, flexShrink: { md: 0 } }}>
          <Drawer
            variant="temporary"
            open={mobileOpen}
            onClose={handleDrawerToggle}
            ModalProps={{ keepMounted: true }}
            sx={{
              display: { xs: 'block', md: 'none' },
              '& .MuiDrawer-paper': { boxSizing: 'border-box', width: drawerWidth },
            }}
          >
            <SidebarContent />
          </Drawer>

          <Drawer
            variant="permanent"
            sx={{
              display: { xs: 'none', md: 'block' },
              '& .MuiDrawer-paper': { boxSizing: 'border-box', width: drawerWidth },
            }}
            open
          >
            <SidebarContent />
          </Drawer>
        </Box>

        <Box component="main" sx={{ flexGrow: 1, p: 3, width: { md: `calc(100% - ${drawerWidth}px)` } }}>
          <Toolbar />

          <Container maxWidth="xl">
            {loading && (
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
                <Loading />
              </Box>
            )}

            {error && (
              <Box sx={{ my: 2 }}>
                <Alert severity="error">{error}</Alert>
              </Box>
            )}

            {!loading && !error && !stats && (
              <Box sx={{ my: 2 }}>
                <EmptyState message="No dashboard data returned from API" />
              </Box>
            )}

            {!loading && !error && stats && (
              <>
                <Grid container spacing={2} alignItems="stretch">
                  <Grid item xs={12} md={8}>
                    <Grid container spacing={2}>
                      <Grid item xs={12} sm={6} md={4}>
                        <StatCard
                          title="Total Employees"
                          value={summary.total_employees ?? '-'}
                          icon={People}
                          color="primary"
                          subtitle="Registered in system"
                        />
                      </Grid>
                      <Grid item xs={12} sm={6} md={3}>
                        <StatCard title="Present Today" value={today.present ?? 0} icon={CheckCircle} color="success" subtitle="Checked in" />
                      </Grid>
                      <Grid item xs={12} sm={6} md={3}>
                        <StatCard title="Absent Today" value={today.absent ?? 0} icon={HighlightOff} color="error" subtitle="No check-in" />
                      </Grid>
                      
                      <Grid item xs={12} sm={6} md={3}>
                         <StatCard
                         title="Attendance %"
                         value={
                            typeof today.attendance_percentage !== "undefined"
                             ? `${today.attendance_percentage}%`
                             : "0%"
                          }
                        icon={Percent}
                        color="secondary"
                        subtitle="Today overall"
                        />
                       </Grid>
                    
                      <Grid item xs={12} sm={6} md={3}>
                        <StatCard title="Late Employees" value={today.late ?? 0} icon={AccessTime} color="info" subtitle="Late check-ins" />
                      </Grid>
                    </Grid>

                    <Box sx={{ mt: 2 }}>
                      <Card elevation={3} sx={{ p: 2 }}>
                        <Typography variant="h6" sx={{ mb: 1 }}>
                          Weekly Attendance
                        </Typography>
                        <WeeklyLineChart
                          data={[
                          {
                          day: "This Week",
                          present: weekly.present || 0,
                          absent: weekly.absent || 0,
                          late: weekly.late || 0
                         }
                         ]}
                         />
                      </Card>
                    </Box>

                    <Box sx={{ mt: 2 }}>
                      <Card elevation={3} sx={{ p: 2 }}>
                        <Typography variant="h6" sx={{ mb: 1 }}>
                          Attendance Trend
                        </Typography>
                        <TrendAreaChart
                          data={
                            Array.isArray(stats.monthly)
                              ? stats.monthly.map((m) => ({ date: m.month || m.label || '-', attendance_percentage: m.attendance_percentage ?? 0 }))
                              : []
                          }
                        />
                      </Card>
                    </Box>
                  </Grid>

                  <Grid item xs={12} md={4}>
                    <Card elevation={3} sx={{ p: 2, mb: 2 }}>
                      <Typography variant="h6" sx={{ mb: 1 }}>
                        Monthly Attendance
                      </Typography>
                      <MonthlyBarChart
                        data={[
                        {
                        month: monthly.month || "Current",
                        present: monthly.present || 0,
                        absent: monthly.absent || 0
                        }
                        ]}
                        />
                    </Card>

                    <Card elevation={3} sx={{ p: 2 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="h6">Latest Activity</Typography>
                        <Button size="small" onClick={() => fetchStats()}>
                          Refresh
                        </Button>
                      </Box>
                      <Box sx={{ mt: 2 }}>
                        <RecentActivityTable rows={recent} />
                      </Box>
                    </Card>
                  </Grid>

                  <Grid item xs={12}>
                    <Card elevation={3} sx={{ p: 2 }}>
                      <Typography variant="h6" sx={{ mb: 1 }}>
                        Latest Attendance Logs
                      </Typography>
                      <AttendanceLogsTable rows={logs} />
                    </Card>
                  </Grid>
                </Grid>
              </>
            )}
          </Container>
        </Box>
      </Box>
    </ThemeProvider>
  );
}