import React, { useEffect, useMemo, useState } from "react";
import axios from "axios";

import {
  Alert,
  Avatar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Drawer,
  FormControl,
  Grid,
  IconButton,
  InputLabel,
  MenuItem,
  Pagination,
  Paper,
  Select,
  Snackbar,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";

import {
  AccessTime,
  Add,
  CalendarToday,
  CheckCircle,
  Delete,
  Edit,
  EventAvailable,
  EventBusy,
  GetApp,
  Login,
  Logout,
  People,
  Refresh,
  Search,
  Visibility,
} from "@mui/icons-material";

/* -------------------------------------------------------------------------- */
/* API                                                                        */
/* -------------------------------------------------------------------------- */

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 15000,
});

const EmployeesService = {
  list: () =>
    api.get("/employees/").then((r) => r.data),

  get: (id) =>
    api.get(`/employees/${id}`).then((r) => r.data),

  create: (data) =>
    api.post("/employees/", data).then((r) => r.data),

  update: (id, data) =>
    api.put(`/employees/${id}`, data).then((r) => r.data),

  remove: (id) =>
    api.delete(`/employees/${id}`).then((r) => r.data),

  history: (id) =>
    api
      .get("/attendance/history", {
        params: {
          employee_id: id,
        },
      })
      .then((r) => r.data),
};

/* -------------------------------------------------------------------------- */
/* RESPONSE HELPERS                                                           */
/* -------------------------------------------------------------------------- */

const getEmployees = (response) => {
  if (Array.isArray(response)) {
    return response;
  }

  return response?.employees || response?.data || [];
};

const getHistory = (response) => {
  if (Array.isArray(response)) {
    return response;
  }

  return response?.history || response?.data || [];
};

/* -------------------------------------------------------------------------- */
/* EMPLOYEE STATUS                                                            */
/* -------------------------------------------------------------------------- */

const normalizeStatus = (employee) => {
  const status =
    employee?.status ??
    employee?.employment_status ??
    (employee?.active === false ? "inactive" : "active");

  return String(status).toLowerCase();
};

/* -------------------------------------------------------------------------- */
/* DATE / TIME HELPERS                                                        */
/* -------------------------------------------------------------------------- */

/**
 * IMPORTANT:
 *
 * Attendance timestamps from the backend are expected to represent UTC.
 *
 * Examples:
 *
 * 2026-08-16T10:33:00
 * 2026-08-16T10:33:00Z
 * 2026-08-16T10:33:00+00:00
 *
 * If the backend does not include a timezone, we explicitly treat it
 * as UTC before converting it to Africa/Harare.
 */
const parseBackendDate = (value) => {
  if (!value) {
    return null;
  }

  if (value instanceof Date) {
    return Number.isNaN(value.getTime())
      ? null
      : value;
  }

  let text = String(value).trim();

  if (!text) {
    return null;
  }

  /*
   * If the backend timestamp does not contain timezone information,
   * assume UTC.
   */
  const hasTimezone =
    /(?:Z|[+-]\d{2}:?\d{2})$/i.test(text);

  if (!hasTimezone) {
    text = `${text}Z`;
  }

  const date = new Date(text);

  if (Number.isNaN(date.getTime())) {
    return null;
  }

  return date;
};

/**
 * Full Zimbabwe date/time.
 *
 * Example:
 * 16 Aug 2026, 12:33
 */
const formatDateTime = (value) => {
  if (!value) {
    return "-";
  }

  const date = parseBackendDate(value);

  if (!date) {
    return String(value);
  }

  return new Intl.DateTimeFormat("en-ZW", {
    timeZone: "Africa/Harare",
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
};

/**
 * Zimbabwe time only.
 *
 * Example:
 * 12:33
 */
const formatTime = (value) => {
  if (!value) {
    return "-";
  }

  const date = parseBackendDate(value);

  if (!date) {
    return String(value);
  }

  return new Intl.DateTimeFormat("en-ZW", {
    timeZone: "Africa/Harare",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
};

/**
 * Zimbabwe date only.
 *
 * Example:
 * 16 Aug 2026
 */
const formatDateOnly = (value) => {
  if (!value) {
    return "-";
  }

  const date = parseBackendDate(value);

  if (!date) {
    return String(value);
  }

  return new Intl.DateTimeFormat("en-ZW", {
    timeZone: "Africa/Harare",
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
};

/**
 * Get YYYY-MM-DD in Zimbabwe time.
 *
 * Used by attendance statistics.
 */
const getZimbabweDateKey = (value) => {
  const date = parseBackendDate(value);

  if (!date) {
    return null;
  }

  const parts = new Intl.DateTimeFormat("en-ZW", {
    timeZone: "Africa/Harare",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(date);

  const year =
    parts.find((p) => p.type === "year")?.value;

  const month =
    parts.find((p) => p.type === "month")?.value;

  const day =
    parts.find((p) => p.type === "day")?.value;

  if (!year || !month || !day) {
    return null;
  }

  return `${year}-${month}-${day}`;
};

/**
 * Get minutes after midnight in Zimbabwe time.
 *
 * Used for average arrival.
 */
const getZimbabweMinutes = (value) => {
  const date = parseBackendDate(value);

  if (!date) {
    return null;
  }

  const parts = new Intl.DateTimeFormat("en-ZW", {
    timeZone: "Africa/Harare",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);

  const hour = Number(
    parts.find((p) => p.type === "hour")?.value || 0
  );

  const minute = Number(
    parts.find((p) => p.type === "minute")?.value || 0
  );

  return hour * 60 + minute;
};

const getInitials = (name = "") =>
  name
    .trim()
    .split(/\s+/)
    .map((x) => x[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

/* -------------------------------------------------------------------------- */
/* ATTENDANCE STATISTICS                                                      */
/* -------------------------------------------------------------------------- */

const calculateStats = (history) => {
  const days = new Set();

  let checkins = 0;
  let checkouts = 0;

  const arrivalMinutes = [];

  let lastAttendance = null;

  history.forEach((item) => {
    const checkIn =
      item?.check_in ||
      item?.checkIn ||
      null;

    const checkOut =
      item?.check_out ||
      item?.checkOut ||
      null;

    /* -------------------------------------------------------------------- */
    /* CHECK IN                                                              */
    /* -------------------------------------------------------------------- */

    if (checkIn) {
      checkins++;

      const dateKey =
        getZimbabweDateKey(checkIn);

      if (dateKey) {
        days.add(dateKey);
      }

      const minutes =
        getZimbabweMinutes(checkIn);

      if (minutes !== null) {
        arrivalMinutes.push(minutes);
      }
    }

    /* -------------------------------------------------------------------- */
    /* CHECK OUT                                                             */
    /* -------------------------------------------------------------------- */

    if (checkOut) {
      checkouts++;
    }

    /* -------------------------------------------------------------------- */
    /* LAST ATTENDANCE                                                       */
    /* -------------------------------------------------------------------- */

    const candidates = [
      checkIn,
      checkOut,
    ].filter(Boolean);

    candidates.forEach((time) => {
      const date = parseBackendDate(time);

      if (date) {
        if (
          !lastAttendance ||
          date > lastAttendance
        ) {
          lastAttendance = date;
        }
      }
    });
  });

  /*
   * Attendance is calculated over a 30-day period.
   */
  const present = Math.min(days.size, 30);

  const absent = Math.max(
    0,
    30 - present
  );

  const average =
    arrivalMinutes.length > 0
      ? Math.round(
          arrivalMinutes.reduce(
            (a, b) => a + b,
            0
          ) / arrivalMinutes.length
        )
      : null;

  const averageArrival =
    average !== null
      ? `${String(
          Math.floor(average / 60)
        ).padStart(2, "0")}:${String(
          average % 60
        ).padStart(2, "0")}`
      : null;

  return {
    attendance: Math.round(
      (present / 30) * 100
    ),

    checkins,

    checkouts,

    present,

    absent,

    averageArrival,

    lastAttendance,
  };
};

/* -------------------------------------------------------------------------- */
/* STAT CARD                                                                  */
/* -------------------------------------------------------------------------- */

function StatCard({
  title,
  value,
  icon: Icon,
  color,
}) {
  return (
    <Card
      elevation={0}
      sx={{
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 3,
        height: "100%",
      }}
    >
      <CardContent>
        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <Box>
            <Typography
              variant="body2"
              color="text.secondary"
            >
              {title}
            </Typography>

            <Typography
              variant="h4"
              fontWeight={800}
              sx={{ mt: 0.5 }}
            >
              {value}
            </Typography>
          </Box>

          <Avatar
            sx={{
              bgcolor: `${color}.main`,
              width: 48,
              height: 48,
            }}
          >
            <Icon />
          </Avatar>
        </Box>
      </CardContent>
    </Card>
  );
}

/* -------------------------------------------------------------------------- */
/* STATUS CHIP                                                                */
/* -------------------------------------------------------------------------- */

function StatusChip({ active }) {
  return (
    <Chip
      size="small"
      label={active ? "Active" : "Inactive"}
      color={active ? "success" : "default"}
      icon={active ? <CheckCircle /> : undefined}
      sx={{
        fontWeight: 600,
      }}
    />
  );
}

/* -------------------------------------------------------------------------- */
/* MAIN COMPONENT                                                             */
/* -------------------------------------------------------------------------- */

export default function Employees() {
  const [employees, setEmployees] = useState([]);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [search, setSearch] = useState("");

  const [department, setDepartment] = useState("All");

  const [status, setStatus] = useState("All");

  const [page, setPage] = useState(1);

  const rowsPerPage = 8;

  const [selected, setSelected] = useState(null);

  const [history, setHistory] = useState([]);

  const [historyLoading, setHistoryLoading] =
    useState(false);

  const [formOpen, setFormOpen] = useState(false);

  const [formMode, setFormMode] = useState("add");

  const [saving, setSaving] = useState(false);

  const [deleteEmployee, setDeleteEmployee] =
    useState(null);

  const [snack, setSnack] = useState({
    open: false,
    message: "",
    severity: "success",
  });

  const [form, setForm] = useState({
    employee_id: "",
    name: "",
    department: "",
    role: "",
    email: "",
    phone: "",
    shift_start: "09:00",
    shift_end: "17:00",
    image: "",
    profile_details: "",
    active: true,
  });

  /* ---------------------------------------------------------------------- */
  /* NOTIFICATIONS                                                           */
  /* ---------------------------------------------------------------------- */

  const notify = (
    message,
    severity = "success"
  ) => {
    setSnack({
      open: true,
      message,
      severity,
    });
  };

  /* ---------------------------------------------------------------------- */
  /* LOAD EMPLOYEES                                                          */
  /* ---------------------------------------------------------------------- */

  const loadEmployees = async () => {
    try {
      setLoading(true);
      setError("");

      const response =
        await EmployeesService.list();

      setEmployees(
        getEmployees(response)
      );
    } catch (err) {
      console.error(
        "Load employees error:",
        err
      );

      setError(
        err?.response?.data?.detail ||
          err?.response?.data?.message ||
          err?.message ||
          "Failed to load employees"
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEmployees();
  }, []);

  /* ---------------------------------------------------------------------- */
  /* STATISTICS                                                              */
  /* ---------------------------------------------------------------------- */

  const stats = useMemo(() => {
    const active =
      employees.filter(
        (employee) =>
          normalizeStatus(employee) ===
          "active"
      ).length;

    return {
      total: employees.length,

      active,

      inactive:
        employees.length - active,
    };
  }, [employees]);

  /* ---------------------------------------------------------------------- */
  /* DEPARTMENTS                                                             */
  /* ---------------------------------------------------------------------- */

  const departments = useMemo(() => {
    return [
      "All",
      ...new Set(
        employees
          .map(
            (employee) =>
              employee.department
          )
          .filter(Boolean)
      ),
    ];
  }, [employees]);

  /* ---------------------------------------------------------------------- */
  /* FILTERS                                                                 */
  /* ---------------------------------------------------------------------- */

  const filtered = useMemo(() => {
    const query =
      search.toLowerCase().trim();

    return employees.filter(
      (employee) => {
        const name =
          employee.name?.toLowerCase() ||
          "";

        const employeeId =
          employee.employee_id
            ?.toLowerCase() || "";

        const email =
          employee.email?.toLowerCase() ||
          "";

        const matchesSearch =
          !query ||
          name.includes(query) ||
          employeeId.includes(query) ||
          email.includes(query);

        const matchesDepartment =
          department === "All" ||
          employee.department ===
            department;

        const employeeStatus =
          normalizeStatus(employee);

        const matchesStatus =
          status === "All" ||
          employeeStatus === status;

        return (
          matchesSearch &&
          matchesDepartment &&
          matchesStatus
        );
      }
    );
  }, [
    employees,
    search,
    department,
    status,
  ]);

  const pageCount = Math.max(
    1,
    Math.ceil(
      filtered.length / rowsPerPage
    )
  );

  const visibleEmployees =
    filtered.slice(
      (page - 1) * rowsPerPage,
      page * rowsPerPage
    );

  /* ---------------------------------------------------------------------- */
  /* FORM RESET                                                              */
  /* ---------------------------------------------------------------------- */

  const resetForm = () => {
    setForm({
      employee_id: "",
      name: "",
      department: "",
      role: "",
      email: "",
      phone: "",
      shift_start: "09:00",
      shift_end: "17:00",
      image: "",
      profile_details: "",
      active: true,
    });
  };

  /* ---------------------------------------------------------------------- */
  /* ADD EMPLOYEE                                                            */
  /* ---------------------------------------------------------------------- */

  const openAdd = () => {
    resetForm();

    setFormMode("add");

    setFormOpen(true);
  };

  /* ---------------------------------------------------------------------- */
  /* EDIT EMPLOYEE                                                           */
  /* ---------------------------------------------------------------------- */

  const openEdit = async (employee) => {
    try {
      const response =
        await EmployeesService.get(
          employee.employee_id
        );

      const record =
        response?.employee ||
        response?.data ||
        response;

      setForm({
        employee_id:
          record?.employee_id ||
          employee.employee_id ||
          "",

        name:
          record?.name ||
          employee.name ||
          "",

        department:
          record?.department ||
          employee.department ||
          "",

        role:
          record?.role ||
          record?.position ||
          employee.role ||
          "",

        email:
          record?.email ||
          employee.email ||
          "",

        phone:
          record?.phone ||
          employee.phone ||
          "",

        shift_start:
          record?.shift_start ||
          employee.shift_start ||
          "09:00",

        shift_end:
          record?.shift_end ||
          employee.shift_end ||
          "17:00",

        image:
          record?.image ||
          employee.image ||
          "",

        profile_details:
          record?.profile_details ||
          "",

        active:
          record?.active ??
          normalizeStatus(employee) ===
            "active",
      });

      setFormMode("edit");

      setFormOpen(true);
    } catch (err) {
      console.error(
        "Open edit error:",
        err
      );

      notify(
        err?.response?.data?.detail ||
          err?.message ||
          "Failed to load employee",
        "error"
      );
    }
  };

  /* ---------------------------------------------------------------------- */
  /* SAVE EMPLOYEE                                                           */
  /* ---------------------------------------------------------------------- */

  const saveEmployee = async () => {
    if (
      !form.employee_id ||
      !form.name
    ) {
      notify(
        "Employee ID and name are required",
        "warning"
      );

      return;
    }

    const payload = {
      employee_id:
        form.employee_id,

      name:
        form.name,

      role:
        form.role || "Employee",

      department:
        form.department || "General",

      email:
        form.email ||
        `${form.employee_id}@company.com`,

      phone:
        form.phone || "",

      status:
        form.active
          ? "active"
          : "inactive",

      shift_start:
        form.shift_start || "09:00",

      shift_end:
        form.shift_end || "17:00",

      image:
        form.image || "",

      profile_details:
        form.profile_details || "",
    };

    try {
      setSaving(true);

      if (formMode === "add") {
        await EmployeesService.create(
          payload
        );

        notify(
          "Employee added successfully"
        );
      } else {
        await EmployeesService.update(
          form.employee_id,
          payload
        );

        notify(
          "Employee updated successfully"
        );
      }

      setFormOpen(false);

      await loadEmployees();
    } catch (err) {
      console.error(
        "Save employee error:",
        err
      );

      notify(
        err?.response?.data?.detail?.[0]
          ?.msg ||
          err?.response?.data?.message ||
          err?.message ||
          "Failed to save employee",
        "error"
      );
    } finally {
      setSaving(false);
    }
  };

  /* ---------------------------------------------------------------------- */
  /* PROFILE / ATTENDANCE HISTORY                                           */
  /* ---------------------------------------------------------------------- */

  const openProfile = async (employee) => {
    try {
      setSelected(employee);

      setHistory([]);

      setHistoryLoading(true);

      const response =
        await EmployeesService.history(
          employee.employee_id
        );

      const historyData =
        getHistory(response);

      console.log(
        "Attendance history:",
        historyData
      );

      setHistory(historyData);
    } catch (err) {
      console.error(
        "Attendance history error:",
        err
      );

      notify(
        err?.response?.data?.detail ||
          err?.message ||
          "Failed to load attendance history",
        "error"
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  const profileStats = useMemo(
    () => calculateStats(history),
    [history]
  );

  /* ---------------------------------------------------------------------- */
  /* DELETE                                                                  */
  /* ---------------------------------------------------------------------- */

  const performDelete = async () => {
    if (!deleteEmployee) {
      return;
    }

    try {
      await EmployeesService.remove(
        deleteEmployee.employee_id
      );

      notify(
        "Employee deleted successfully"
      );

      setDeleteEmployee(null);

      setSelected(null);

      await loadEmployees();
    } catch (err) {
      console.error(
        "Delete employee error:",
        err
      );

      notify(
        err?.response?.data?.detail ||
          err?.message ||
          "Failed to delete employee",
        "error"
      );
    }
  };

  /* ---------------------------------------------------------------------- */
  /* EXPORT                                                                  */
  /* ---------------------------------------------------------------------- */

  const exportCSV = () => {
    const headers = [
      "Employee ID",
      "Name",
      "Department",
      "Status",
    ];

    const rows =
      employees.map(
        (employee) => [
          employee.employee_id || "",
          employee.name || "",
          employee.department || "",
          normalizeStatus(employee),
        ]
      );

    const csv = [
      headers,
      ...rows,
    ]
      .map((row) =>
        row
          .map(
            (value) =>
              `"${String(value).replaceAll(
                '"',
                '""'
              )}"`
          )
          .join(",")
      )
      .join("\n");

    const blob = new Blob(
      [csv],
      {
        type:
          "text/csv;charset=utf-8",
      }
    );

    const url =
      URL.createObjectURL(blob);

    const link =
      document.createElement("a");

    link.href = url;

    link.download =
      "employees.csv";

    link.click();

    URL.revokeObjectURL(url);
  };

  /* ---------------------------------------------------------------------- */
  /* RENDER                                                                  */
  /* ---------------------------------------------------------------------- */

  return (
    <Box
      sx={{
        p: {
          xs: 2,
          md: 3,
        },
      }}
    >
      {/* ================================================================== */}
      {/* HEADER                                                             */}
      {/* ================================================================== */}

      <Box
        sx={{
          display: "flex",
          justifyContent:
            "space-between",
          alignItems: {
            xs: "flex-start",
            md: "center",
          },
          gap: 2,
          mb: 3,
          flexWrap: "wrap",
        }}
      >
        <Box>
          <Typography
            variant="h4"
            fontWeight={800}
          >
            Employees
          </Typography>

          <Typography color="text.secondary">
            Manage employees and attendance
            records
          </Typography>
        </Box>

        <Stack
          direction="row"
          spacing={1}
        >
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={loadEmployees}
          >
            Refresh
          </Button>

          <Button
            variant="outlined"
            startIcon={<GetApp />}
            onClick={exportCSV}
          >
            Export
          </Button>

          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={openAdd}
          >
            Add Employee
          </Button>
        </Stack>
      </Box>

      {/* ================================================================== */}
      {/* STATISTICS                                                         */}
      {/* ================================================================== */}

      <Grid
        container
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Grid item xs={12} sm={4}>
          <StatCard
            title="Total Employees"
            value={stats.total}
            icon={People}
            color="primary"
          />
        </Grid>

        <Grid item xs={12} sm={4}>
          <StatCard
            title="Active"
            value={stats.active}
            icon={CheckCircle}
            color="success"
          />
        </Grid>

        <Grid item xs={12} sm={4}>
          <StatCard
            title="Inactive"
            value={stats.inactive}
            icon={EventBusy}
            color="warning"
          />
        </Grid>
      </Grid>

      {/* ================================================================== */}
      {/* SEARCH AND FILTERS                                                 */}
      {/* ================================================================== */}

      <Card
        elevation={0}
        sx={{
          border: "1px solid",
          borderColor: "divider",
          borderRadius: 3,
          mb: 2,
        }}
      >
        <CardContent>
          <Grid
            container
            spacing={2}
          >
            <Grid
              item
              xs={12}
              md={6}
            >
              <TextField
                fullWidth
                size="small"
                placeholder="Search by name, ID or email..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                InputProps={{
                  startAdornment: (
                    <Search
                      sx={{
                        mr: 1,
                        color:
                          "text.secondary",
                      }}
                    />
                  ),
                }}
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
              md={3}
            >
              <FormControl
                fullWidth
                size="small"
              >
                <InputLabel>
                  Department
                </InputLabel>

                <Select
                  value={department}
                  label="Department"
                  onChange={(e) => {
                    setDepartment(
                      e.target.value
                    );
                    setPage(1);
                  }}
                >
                  {departments.map(
                    (item) => (
                      <MenuItem
                        key={item}
                        value={item}
                      >
                        {item}
                      </MenuItem>
                    )
                  )}
                </Select>
              </FormControl>
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
              md={3}
            >
              <FormControl
                fullWidth
                size="small"
              >
                <InputLabel>
                  Status
                </InputLabel>

                <Select
                  value={status}
                  label="Status"
                  onChange={(e) => {
                    setStatus(
                      e.target.value
                    );
                    setPage(1);
                  }}
                >
                  <MenuItem value="All">
                    All
                  </MenuItem>

                  <MenuItem value="active">
                    Active
                  </MenuItem>

                  <MenuItem value="inactive">
                    Inactive
                  </MenuItem>
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* ================================================================== */}
      {/* EMPLOYEE TABLE                                                     */}
      {/* ================================================================== */}

      <Card
        elevation={0}
        sx={{
          border: "1px solid",
          borderColor: "divider",
          borderRadius: 3,
          overflow: "hidden",
        }}
      >
        {loading ? (
          <Box
            sx={{
              minHeight: 300,
              display: "flex",
              alignItems: "center",
              justifyContent:
                "center",
            }}
          >
            <CircularProgress />
          </Box>
        ) : error ? (
          <Alert
            severity="error"
            sx={{ m: 2 }}
          >
            {error}
          </Alert>
        ) : visibleEmployees.length ===
          0 ? (
          <Box
            sx={{
              textAlign: "center",
              py: 8,
            }}
          >
            <People
              sx={{
                fontSize: 50,
                color:
                  "text.disabled",
              }}
            />

            <Typography
              variant="h6"
              sx={{ mt: 1 }}
            >
              No employees found
            </Typography>

            <Typography color="text.secondary">
              Try changing your search or
              filters.
            </Typography>
          </Box>
        ) : (
          <>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>
                      Employee
                    </TableCell>

                    <TableCell>
                      ID
                    </TableCell>

                    <TableCell>
                      Department
                    </TableCell>

                    <TableCell>
                      Status
                    </TableCell>

                    <TableCell align="right">
                      Actions
                    </TableCell>
                  </TableRow>
                </TableHead>

                <TableBody>
                  {visibleEmployees.map(
                    (employee) => {
                      const active =
                        normalizeStatus(
                          employee
                        ) === "active";

                      return (
                        <TableRow
                          hover
                          key={
                            employee._id ||
                            employee.employee_id
                          }
                        >
                          <TableCell>
                            <Box
                              sx={{
                                display:
                                  "flex",
                                alignItems:
                                  "center",
                                gap: 1.5,
                              }}
                            >
                              <Avatar
                                src={
                                  employee.image ||
                                  undefined
                                }
                                sx={{
                                  bgcolor:
                                    "primary.main",
                                }}
                              >
                                {getInitials(
                                  employee.name
                                )}
                              </Avatar>

                              <Box>
                                <Typography
                                  fontWeight={700}
                                >
                                  {employee.name ||
                                    "Unknown"}
                                </Typography>

                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                >
                                  {employee.email ||
                                    "No email"}
                                </Typography>
                              </Box>
                            </Box>
                          </TableCell>

                          <TableCell>
                            <Typography fontWeight={600}>
                              {employee.employee_id ||
                                "-"}
                            </Typography>
                          </TableCell>

                          <TableCell>
                            {employee.department ||
                              "General"}
                          </TableCell>

                          <TableCell>
                            <StatusChip
                              active={active}
                            />
                          </TableCell>

                          <TableCell align="right">
                            <IconButton
                              size="small"
                              onClick={() =>
                                openProfile(
                                  employee
                                )
                              }
                            >
                              <Visibility />
                            </IconButton>

                            <IconButton
                              size="small"
                              onClick={() =>
                                openEdit(
                                  employee
                                )
                              }
                            >
                              <Edit />
                            </IconButton>

                            <IconButton
                              size="small"
                              color="error"
                              onClick={() =>
                                setDeleteEmployee(
                                  employee
                                )
                              }
                            >
                              <Delete />
                            </IconButton>
                          </TableCell>
                        </TableRow>
                      );
                    }
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            <Divider />

            <Box
              sx={{
                display: "flex",
                justifyContent:
                  "space-between",
                alignItems: "center",
                p: 2,
                flexWrap: "wrap",
                gap: 2,
              }}
            >
              <Typography
                variant="body2"
                color="text.secondary"
              >
                Showing{" "}
                {visibleEmployees.length}{" "}
                of {filtered.length}{" "}
                employees
              </Typography>

              <Pagination
                count={pageCount}
                page={page}
                onChange={(_, value) =>
                  setPage(value)
                }
                color="primary"
              />
            </Box>
          </>
        )}
      </Card>

      {/* ================================================================== */}
      {/* ADD / EDIT DIALOG                                                  */}
      {/* ================================================================== */}

      <Dialog
        open={formOpen}
        onClose={() =>
          !saving &&
          setFormOpen(false)
        }
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>
          <Typography
            variant="h5"
            fontWeight={800}
          >
            {formMode === "add"
              ? "Add Employee"
              : "Edit Employee"}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
          >
            Employee profile and work
            information
          </Typography>
        </DialogTitle>

        <DialogContent dividers>
          <Grid
            container
            spacing={2}
          >
            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                required
                label="Employee ID"
                value={form.employee_id}
                disabled={
                  formMode === "edit"
                }
                onChange={(e) =>
                  setForm({
                    ...form,
                    employee_id:
                      e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                required
                label="Full Name"
                value={form.name}
                onChange={(e) =>
                  setForm({
                    ...form,
                    name: e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                label="Department"
                value={form.department}
                onChange={(e) =>
                  setForm({
                    ...form,
                    department:
                      e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                label="Role"
                value={form.role}
                onChange={(e) =>
                  setForm({
                    ...form,
                    role: e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                label="Email"
                value={form.email}
                onChange={(e) =>
                  setForm({
                    ...form,
                    email: e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                label="Phone"
                value={form.phone}
                onChange={(e) =>
                  setForm({
                    ...form,
                    phone: e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                type="time"
                label="Shift Start"
                value={form.shift_start}
                onChange={(e) =>
                  setForm({
                    ...form,
                    shift_start:
                      e.target.value,
                  })
                }
                InputLabelProps={{
                  shrink: true,
                }}
              />
            </Grid>

            <Grid
              item
              xs={12}
              sm={6}
            >
              <TextField
                fullWidth
                type="time"
                label="Shift End"
                value={form.shift_end}
                onChange={(e) =>
                  setForm({
                    ...form,
                    shift_end:
                      e.target.value,
                  })
                }
                InputLabelProps={{
                  shrink: true,
                }}
              />
            </Grid>

            <Grid
              item
              xs={12}
            >
              <TextField
                fullWidth
                label="Profile Image URL"
                value={form.image}
                onChange={(e) =>
                  setForm({
                    ...form,
                    image: e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
            >
              <TextField
                fullWidth
                multiline
                minRows={3}
                label="Profile Details"
                value={
                  form.profile_details
                }
                onChange={(e) =>
                  setForm({
                    ...form,
                    profile_details:
                      e.target.value,
                  })
                }
              />
            </Grid>

            <Grid
              item
              xs={12}
            >
              <Paper
                variant="outlined"
                sx={{
                  p: 1.5,
                  borderRadius: 2,
                }}
              >
                <Box
                  sx={{
                    display: "flex",
                    justifyContent:
                      "space-between",
                    alignItems: "center",
                  }}
                >
                  <Box>
                    <Typography fontWeight={600}>
                      Employee Status
                    </Typography>

                    <Typography
                      variant="caption"
                      color="text.secondary"
                    >
                      Allow this employee to
                      access attendance
                    </Typography>
                  </Box>

                  <Switch
                    checked={form.active}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        active:
                          e.target.checked,
                      })
                    }
                    color="success"
                  />
                </Box>
              </Paper>
            </Grid>
          </Grid>
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button
            onClick={() =>
              setFormOpen(false)
            }
            disabled={saving}
          >
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={saveEmployee}
            disabled={saving}
          >
            {saving ? (
              <CircularProgress
                size={22}
                color="inherit"
              />
            ) : formMode === "add" ? (
              "Create Employee"
            ) : (
              "Save Changes"
            )}
          </Button>
        </DialogActions>
      </Dialog>

      {/* ================================================================== */}
      {/* PROFILE DRAWER                                                     */}
      {/* ================================================================== */}

      <Drawer
        anchor="right"
        open={Boolean(selected)}
        onClose={() =>
          setSelected(null)
        }
        PaperProps={{
          sx: {
            width: {
              xs: "100%",
              sm: 560,
            },
          },
        }}
      >
        {selected && (
          <Box sx={{ p: 3 }}>
            {/* PROFILE HEADER */}

            <Box
              sx={{
                display: "flex",
                justifyContent:
                  "space-between",
                alignItems: "center",
                mb: 3,
              }}
            >
              <Typography
                variant="h5"
                fontWeight={800}
              >
                Employee Profile
              </Typography>

              <IconButton
                onClick={() =>
                  setSelected(null)
                }
              >
                ✕
              </IconButton>
            </Box>

            {/* EMPLOYEE INFORMATION */}

            <Card
              elevation={0}
              sx={{
                border: "1px solid",
                borderColor: "divider",
                borderRadius: 3,
                mb: 3,
              }}
            >
              <CardContent>
                <Box
                  sx={{
                    display: "flex",
                    gap: 2,
                    alignItems: "center",
                  }}
                >
                  <Avatar
                    src={
                      selected.image ||
                      undefined
                    }
                    sx={{
                      width: 80,
                      height: 80,
                      bgcolor:
                        "primary.main",
                      fontSize: 28,
                      fontWeight: 700,
                    }}
                  >
                    {getInitials(
                      selected.name
                    )}
                  </Avatar>

                  <Box>
                    <Typography
                      variant="h5"
                      fontWeight={800}
                    >
                      {selected.name}
                    </Typography>

                    <Typography color="text.secondary">
                      {selected.role ||
                        selected.position ||
                        "Employee"}
                    </Typography>

                    <Typography
                      variant="body2"
                      color="text.secondary"
                    >
                      {selected.employee_id}
                    </Typography>

                    <Box sx={{ mt: 1 }}>
                      <StatusChip
                        active={
                          normalizeStatus(
                            selected
                          ) === "active"
                        }
                      />
                    </Box>
                  </Box>
                </Box>

                <Divider sx={{ my: 2 }} />

                <Grid
                  container
                  spacing={2}
                >
                  <Grid
                    item
                    xs={12}
                  >
                    <Typography
                      variant="caption"
                      color="text.secondary"
                    >
                      Department
                    </Typography>

                    <Typography fontWeight={600}>
                      {selected.department ||
                        "General"}
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>

            {/* ATTENDANCE OVERVIEW */}

            <Typography
              variant="h6"
              fontWeight={800}
              sx={{ mb: 1.5 }}
            >
              Attendance Overview
            </Typography>

            <Grid
              container
              spacing={1.5}
            >
              {[
                {
                  label: "Attendance",
                  value: `${profileStats.attendance}%`,
                  icon: EventAvailable,
                  color: "primary",
                },
                {
                  label: "Check-ins",
                  value:
                    profileStats.checkins,
                  icon: Login,
                  color: "success",
                },
                {
                  label: "Check-outs",
                  value:
                    profileStats.checkouts,
                  icon: Logout,
                  color: "info",
                },
                {
                  label: "Days Present",
                  value:
                    profileStats.present,
                  icon: CheckCircle,
                  color: "success",
                },
                {
                  label: "Days Absent",
                  value:
                    profileStats.absent,
                  icon: EventBusy,
                  color: "warning",
                },
                {
                  label: "Avg Arrival",
                  value:
                    profileStats.averageArrival ||
                    "-",
                  icon: AccessTime,
                  color: "secondary",
                },
              ].map((item) => {
                const Icon = item.icon;

                return (
                  <Grid
                    item
                    xs={6}
                    sm={4}
                    key={item.label}
                  >
                    <Card
                      elevation={0}
                      sx={{
                        border:
                          "1px solid",
                        borderColor:
                          "divider",
                        borderRadius: 2,
                      }}
                    >
                      <CardContent
                        sx={{
                          p: 1.5,
                        }}
                      >
                        <Icon
                          color={
                            item.color
                          }
                          fontSize="small"
                        />

                        <Typography
                          variant="caption"
                          color="text.secondary"
                          display="block"
                        >
                          {item.label}
                        </Typography>

                        <Typography
                          variant="h6"
                          fontWeight={800}
                        >
                          {item.value}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Grid>
                );
              })}
            </Grid>

            {/* LAST ATTENDANCE */}

            <Card
              elevation={0}
              sx={{
                mt: 2,
                border: "1px solid",
                borderColor: "divider",
                borderRadius: 2,
              }}
            >
              <CardContent>
                <Box
                  sx={{
                    display: "flex",
                    alignItems: "center",
                    gap: 1,
                  }}
                >
                  <CalendarToday color="primary" />

                  <Box>
                    <Typography
                      variant="caption"
                      color="text.secondary"
                    >
                      Last Attendance
                    </Typography>

                    <Typography fontWeight={700}>
                      {profileStats.lastAttendance
                        ? formatDateTime(
                            profileStats.lastAttendance
                          )
                        : "No attendance recorded"}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>

            {/* ================================================================= */}
            {/* ATTENDANCE HISTORY                                               */}
            {/* ================================================================= */}

            <Typography
              variant="h6"
              fontWeight={800}
              sx={{
                mt: 3,
                mb: 1.5,
              }}
            >
              Attendance History
            </Typography>

            {historyLoading ? (
              <Box
                sx={{
                  display: "flex",
                  justifyContent:
                    "center",
                  py: 5,
                }}
              >
                <CircularProgress />
              </Box>
            ) : history.length === 0 ? (
              <Paper
                variant="outlined"
                sx={{
                  p: 3,
                  textAlign: "center",
                }}
              >
                <Typography color="text.secondary">
                  No attendance history
                  found.
                </Typography>
              </Paper>
            ) : (
              <TableContainer
                component={Paper}
                variant="outlined"
                sx={{
                  borderRadius: 2,
                }}
              >
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>
                        Date
                      </TableCell>

                      <TableCell>
                        In
                      </TableCell>

                      <TableCell>
                        Out
                      </TableCell>

                      <TableCell>
                        Status
                      </TableCell>
                    </TableRow>
                  </TableHead>

                  <TableBody>
                    {history.map(
                      (
                        record,
                        index
                      ) => {
                        const checkIn =
                          record?.check_in ||
                          record?.checkIn ||
                          null;

                        const checkOut =
                          record?.check_out ||
                          record?.checkOut ||
                          null;

                        const status =
                          record?.status ||
                          "Present";

                        return (
                          <TableRow
                            key={
                              record?.attendance_id ||
                              `${record?.date || ""}-${checkIn || ""}-${index}`
                            }
                          >
                            {/* DATE */}

                            <TableCell>
                              {checkIn
                                ? formatDateOnly(
                                    checkIn
                                  )
                                : record?.date ||
                                  "-"}
                            </TableCell>

                            {/* CHECK IN */}

                            <TableCell>
                              {checkIn
                                ? formatTime(
                                    checkIn
                                  )
                                : "-"}
                            </TableCell>

                            {/* CHECK OUT */}

                            <TableCell>
                              {checkOut
                                ? formatTime(
                                    checkOut
                                  )
                                : "-"}
                            </TableCell>

                            {/* STATUS */}

                            <TableCell>
                              <Chip
                                size="small"
                                label={
                                  status
                                }
                                color={
                                  String(
                                    status
                                  ).toLowerCase() ===
                                  "absent"
                                    ? "error"
                                    : "success"
                                }
                              />
                            </TableCell>
                          </TableRow>
                        );
                      }
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
            )}

            {/* PROFILE ACTIONS */}

            <Stack
              direction="row"
              spacing={1}
              sx={{ mt: 3 }}
            >
              <Button
                fullWidth
                variant="outlined"
                startIcon={<Edit />}
                onClick={() =>
                  openEdit(selected)
                }
              >
                Edit
              </Button>

              <Button
                fullWidth
                color="error"
                variant="outlined"
                startIcon={<Delete />}
                onClick={() =>
                  setDeleteEmployee(
                    selected
                  )
                }
              >
                Delete
              </Button>
            </Stack>
          </Box>
        )}
      </Drawer>

      {/* ================================================================== */}
      {/* DELETE DIALOG                                                       */}
      {/* ================================================================== */}

      <Dialog
        open={Boolean(deleteEmployee)}
        onClose={() =>
          setDeleteEmployee(null)
        }
      >
        <DialogTitle>
          Delete Employee?
        </DialogTitle>

        <DialogContent>
          <Typography>
            Are you sure you want to
            delete{" "}
            <strong>
              {deleteEmployee?.name}
            </strong>
            ?
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ mt: 1 }}
          >
            This action cannot be undone.
          </Typography>
        </DialogContent>

        <DialogActions>
          <Button
            onClick={() =>
              setDeleteEmployee(null)
            }
          >
            Cancel
          </Button>

          <Button
            color="error"
            variant="contained"
            onClick={performDelete}
          >
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* ================================================================== */}
      {/* NOTIFICATIONS                                                       */}
      {/* ================================================================== */}

      <Snackbar
        open={snack.open}
        autoHideDuration={4000}
        onClose={() =>
          setSnack({
            ...snack,
            open: false,
          })
        }
        anchorOrigin={{
          vertical: "bottom",
          horizontal: "right",
        }}
      >
        <Alert
          severity={snack.severity}
          onClose={() =>
            setSnack({
              ...snack,
              open: false,
            })
          }
        >
          {snack.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}