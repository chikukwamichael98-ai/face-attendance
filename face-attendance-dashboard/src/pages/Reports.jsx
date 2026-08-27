import React, { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";

import api from "../services/api";

/*
 * ============================================================
 * FORMAT TIME
 * ============================================================
 */
function formatTime(value) {
  if (!value) {
    return "—";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

/*
 * ============================================================
 * CALCULATE HOURS WORKED
 * ============================================================
 *
 * If check_out exists:
 *
 *     check_out - check_in
 *
 * If check_out does not exist:
 *
 *     current time - check_in
 *
 * This allows the report to show:
 *
 *     2h 15m
 *
 * even while an employee is still working.
 */
function calculateHoursWorked(checkIn, checkOut) {
  if (!checkIn) {
    return "--";
  }

  const start = new Date(checkIn);

  if (Number.isNaN(start.getTime())) {
    return "--";
  }

  const end = checkOut
    ? new Date(checkOut)
    : new Date();

  if (Number.isNaN(end.getTime())) {
    return "--";
  }

  const differenceMs = end.getTime() - start.getTime();

  /*
   * Protect against invalid negative durations.
   */
  if (differenceMs < 0) {
    return "--";
  }

  const totalMinutes = Math.floor(
    differenceMs / (1000 * 60)
  );

  const hours = Math.floor(totalMinutes / 60);

  const minutes = totalMinutes % 60;

  return `${hours}h ${minutes}m`;
}

/*
 * ============================================================
 * NORMALIZE HOURS WORKED
 * ============================================================
 *
 * Backend may return:
 *
 *     "2h 30m"
 *
 * or
 *
 *     "--"
 *
 * or possibly duration_hours.
 */
function getHoursWorked(employee) {
  /*
   * If employee is absent, don't show elapsed time.
   */
  if (
    !employee?.check_in &&
    !employee?.check_out
  ) {
    return "--";
  }

  /*
   * Prefer backend calculated value when available.
   */
  if (
    employee?.hours_worked &&
    employee.hours_worked !== "--"
  ) {
    return employee.hours_worked;
  }

  /*
   * If backend gives duration_hours,
   * convert it to a readable format.
   */
  if (
    typeof employee?.duration_hours === "number" &&
    Number.isFinite(employee.duration_hours)
  ) {
    const totalMinutes = Math.round(
      employee.duration_hours * 60
    );

    const hours = Math.floor(
      totalMinutes / 60
    );

    const minutes = totalMinutes % 60;

    return `${hours}h ${minutes}m`;
  }

  /*
   * Otherwise calculate it here.
   */
  return calculateHoursWorked(
    employee.check_in,
    employee.check_out
  );
}

/*
 * ============================================================
 * STATUS
 * ============================================================
 */
function getStatus(employee) {
  if (!employee) {
    return "absent";
  }

  if (employee.status === "checked_out") {
    return "checked_out";
  }

  if (employee.status === "present") {
    return "present";
  }

  /*
   * If there is a check-in, the employee is present
   * even if the backend did not provide a status.
   */
  if (employee.check_in) {
    return "present";
  }

  return "absent";
}

/*
 * ============================================================
 * REPORTS COMPONENT
 * ============================================================
 */
function Reports() {
  const [selectedDate, setSelectedDate] =
    useState(
      new Date().toISOString().split("T")[0]
    );

  const [report, setReport] = useState(null);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] = useState("");

  /*
   * ==========================================================
   * LOAD REPORT
   * ==========================================================
   */
  const loadReport = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get(
        `/attendance-history/daily-summary/${selectedDate}`
      );

      if (
        response?.data?.status === "success"
      ) {
        setReport(response.data.data);
      } else {
        setReport(null);

        setError(
          "Unable to load the attendance report."
        );
      }
    } catch (err) {
      console.error(
        "Failed to load report:",
        err
      );

      setReport(null);

      setError(
        err?.response?.data?.detail ||
          "Failed to load the attendance report."
      );
    } finally {
      setLoading(false);
    }
  };

  /*
   * ==========================================================
   * LOAD WHEN DATE CHANGES
   * ==========================================================
   */
  useEffect(() => {
    loadReport();
  }, [selectedDate]);

  /*
   * ==========================================================
   * REPORT DATA
   * ==========================================================
   */
  const summary = report?.summary || {};

  const attendance =
    report?.attendance || [];

  /*
   * ==========================================================
   * SUMMARY VALUES
   * ==========================================================
   */
  const totalEmployees =
    summary.total_employees ?? attendance.length;

  const presentEmployees =
    summary.present ??
    attendance.filter(
      (employee) =>
        getStatus(employee) === "present" ||
        getStatus(employee) === "checked_out"
    ).length;

  const absentEmployees =
    summary.absent ??
    Math.max(
      0,
      totalEmployees - presentEmployees
    );

  const attendancePercentage =
    summary.attendance_percentage ??
    (
      totalEmployees > 0
        ? (presentEmployees /
            totalEmployees) *
          100
        : 0
    );

  /*
   * ==========================================================
   * RENDER
   * ==========================================================
   */
  return (
    <Box sx={{ p: 3 }}>
      {/* =====================================================
          PAGE HEADER
      ====================================================== */}
      <Box sx={{ mb: 3 }}>
        <Typography
          variant="h4"
          sx={{ fontWeight: 700 }}
        >
          Reports
        </Typography>

        <Typography
          color="text.secondary"
          sx={{ mt: 0.5 }}
        >
          Daily employee attendance report
        </Typography>
      </Box>

      {/* =====================================================
          DATE SELECTOR
      ====================================================== */}
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Stack
          direction={{
            xs: "column",
            sm: "row",
          }}
          spacing={2}
          alignItems={{
            sm: "center",
          }}
          justifyContent="space-between"
        >
          <Box>
            <Typography
              variant="h6"
              fontWeight={700}
            >
              Attendance Report
            </Typography>

            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ mt: 0.5 }}
            >
              Select a date to view the
              attendance report.
            </Typography>
          </Box>

          <Stack
            direction={{
              xs: "column",
              sm: "row",
            }}
            spacing={2}
          >
            <TextField
              label="Report Date"
              type="date"
              value={selectedDate}
              onChange={(event) =>
                setSelectedDate(
                  event.target.value
                )
              }
              size="small"
              InputLabelProps={{
                shrink: true,
              }}
            />

            <Button
              variant="contained"
              onClick={loadReport}
              disabled={loading}
            >
              Refresh Report
            </Button>
          </Stack>
        </Stack>
      </Paper>

      {/* =====================================================
          ERROR
      ====================================================== */}
      {error && (
        <Alert
          severity="error"
          sx={{ mb: 3 }}
        >
          {error}
        </Alert>
      )}

      {/* =====================================================
          LOADING
      ====================================================== */}
      {loading ? (
        <Paper
          sx={{
            minHeight: 300,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <CircularProgress />
        </Paper>
      ) : report ? (
        <>
          {/* =================================================
              SUMMARY CARDS
          ================================================== */}
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: {
                xs: "1fr",
                sm: "repeat(2, 1fr)",
                md: "repeat(4, 1fr)",
              },
              gap: 2,
              mb: 3,
            }}
          >
            {/* TOTAL */}
            <Paper sx={{ p: 2.5 }}>
              <Typography
                variant="body2"
                color="text.secondary"
              >
                Total Employees
              </Typography>

              <Typography
                variant="h4"
                fontWeight={700}
                sx={{ mt: 1 }}
              >
                {totalEmployees}
              </Typography>
            </Paper>

            {/* PRESENT */}
            <Paper sx={{ p: 2.5 }}>
              <Typography
                variant="body2"
                color="text.secondary"
              >
                Present
              </Typography>

              <Typography
                variant="h4"
                fontWeight={700}
                color="success.main"
                sx={{ mt: 1 }}
              >
                {presentEmployees}
              </Typography>
            </Paper>

            {/* ABSENT */}
            <Paper sx={{ p: 2.5 }}>
              <Typography
                variant="body2"
                color="text.secondary"
              >
                Absent
              </Typography>

              <Typography
                variant="h4"
                fontWeight={700}
                color="error.main"
                sx={{ mt: 1 }}
              >
                {absentEmployees}
              </Typography>
            </Paper>

            {/* ATTENDANCE RATE */}
            <Paper sx={{ p: 2.5 }}>
              <Typography
                variant="body2"
                color="text.secondary"
              >
                Attendance Rate
              </Typography>

              <Typography
                variant="h4"
                fontWeight={700}
                color="primary.main"
                sx={{ mt: 1 }}
              >
                {Number(
                  attendancePercentage
                ).toFixed(2)}
                %
              </Typography>
            </Paper>
          </Box>

          {/* =================================================
              REPORT TABLE
          ================================================== */}
          <Paper>
            {/* TABLE HEADER */}
            <Box
              sx={{
                p: 2.5,
                borderBottom: "1px solid",
                borderColor: "divider",
              }}
            >
              <Typography
                variant="h6"
                fontWeight={700}
              >
                Employee Attendance
              </Typography>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{ mt: 0.5 }}
              >
                Attendance records for{" "}
                {selectedDate}
              </Typography>
            </Box>

            {/* TABLE */}
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>
                      <strong>
                        Employee
                      </strong>
                    </TableCell>

                    <TableCell>
                      <strong>
                        Employee ID
                      </strong>
                    </TableCell>

                    <TableCell>
                      <strong>
                        Check In
                      </strong>
                    </TableCell>

                    <TableCell>
                      <strong>
                        Check Out
                      </strong>
                    </TableCell>

                    <TableCell>
                      <strong>
                        Hours Worked
                      </strong>
                    </TableCell>

                    <TableCell>
                      <strong>
                        Status
                      </strong>
                    </TableCell>
                  </TableRow>
                </TableHead>

                <TableBody>
                  {attendance.length ===
                  0 ? (
                    <TableRow>
                      <TableCell
                        colSpan={6}
                        align="center"
                      >
                        <Typography
                          color="text.secondary"
                          sx={{ py: 5 }}
                        >
                          No attendance
                          records found.
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ) : (
                    attendance.map(
                      (
                        employee,
                        index
                      ) => {
                        const status =
                          getStatus(
                            employee
                          );

                        const isPresent =
                          status ===
                            "present" ||
                          status ===
                            "checked_out";

                        const hoursWorked =
                          getHoursWorked(
                            employee
                          );

                        return (
                          <TableRow
                            key={
                              employee.employee_id ||
                              index
                            }
                            hover
                          >
                            {/* EMPLOYEE */}
                            <TableCell>
                              <Typography
                                fontWeight={600}
                              >
                                {employee.employee_name ||
                                  employee.name ||
                                  "Unknown Employee"}
                              </Typography>

                              {/* DEPARTMENT */}
                              {employee.department && (
                                <Typography
                                  variant="body2"
                                  color="text.secondary"
                                >
                                  {
                                    employee.department
                                  }
                                </Typography>
                              )}
                            </TableCell>

                            {/* EMPLOYEE ID */}
                            <TableCell>
                              {employee.employee_id ||
                                "—"}
                            </TableCell>

                            {/* CHECK IN */}
                            <TableCell>
                              {formatTime(
                                employee.check_in
                              )}
                            </TableCell>

                            {/* CHECK OUT */}
                            <TableCell>
                              {formatTime(
                                employee.check_out
                              )}
                            </TableCell>

                            {/* HOURS WORKED */}
                            <TableCell>
                              <Typography
                                fontWeight={
                                  isPresent
                                    ? 600
                                    : 400
                                }
                                color={
                                  isPresent
                                    ? "text.primary"
                                    : "text.secondary"
                                }
                              >
                                {hoursWorked}
                              </Typography>
                            </TableCell>

                            {/* STATUS */}
                            <TableCell>
                              <Chip
                                label={
                                  status ===
                                  "checked_out"
                                    ? "Checked Out"
                                    : isPresent
                                    ? "Present"
                                    : "Absent"
                                }
                                color={
                                  status ===
                                  "checked_out"
                                    ? "primary"
                                    : isPresent
                                    ? "success"
                                    : "error"
                                }
                                size="small"
                              />
                            </TableCell>
                          </TableRow>
                        );
                      }
                    )
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </>
      ) : (
        <Paper
          sx={{
            p: 5,
            textAlign: "center",
          }}
        >
          <Typography color="text.secondary">
            Select a date to generate the
            attendance report.
          </Typography>
        </Paper>
      )}
    </Box>
  );
}

export default Reports;