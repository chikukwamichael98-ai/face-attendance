import React, { useEffect, useMemo, useState } from "react";

import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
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
 * DATE HELPERS
 * ============================================================
 */

function getLocalDateString() {
  const date = new Date();

  const year = date.getFullYear();

  const month = String(
    date.getMonth() + 1
  ).padStart(2, "0");

  const day = String(
    date.getDate()
  ).padStart(2, "0");

  return `${year}-${month}-${day}`;
}


/*
 * ============================================================
 * RESPONSE HELPERS
 * ============================================================
 */

function getEmployees(response) {
  const data = response?.data;

  if (Array.isArray(data)) {
    return data;
  }

  if (Array.isArray(data?.data)) {
    return data.data;
  }

  if (Array.isArray(data?.data?.employees)) {
    return data.data.employees;
  }

  if (Array.isArray(data?.employees)) {
    return data.employees;
  }

  return [];
}


function getAttendanceRecords(response) {
  const data = response?.data;

  if (Array.isArray(data)) {
    return data;
  }

  if (Array.isArray(data?.data?.records)) {
    return data.data.records;
  }

  if (Array.isArray(data?.records)) {
    return data.records;
  }

  return [];
}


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
 * FORMAT DATE
 * ============================================================
 */

function formatDate(value) {
  if (!value) {
    return "—";
  }

  if (
    typeof value === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(value)
  ) {
    const [
      year,
      month,
      day,
    ] = value.split("-");

    return `${month}/${day}/${year}`;
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleDateString();
}


/*
 * ============================================================
 * EMPLOYEE NAME
 * ============================================================
 */

function getEmployeeName(employee) {
  return (
    employee?.name ||
    employee?.full_name ||
    employee?.fullName ||
    employee?.employee_name ||
    employee?.employeeName ||
    `${employee?.first_name || ""} ${
      employee?.last_name || ""
    }`.trim() ||
    "Unknown Employee"
  );
}


/*
 * ============================================================
 * EMPLOYEE ID
 * ============================================================
 */

function getEmployeeId(employee) {
  return (
    employee?.employee_id ||
    employee?.employeeId ||
    employee?.employeeID ||
    employee?.id ||
    ""
  );
}


/*
 * ============================================================
 * DEPARTMENT
 * ============================================================
 *
 * Different backend versions may use different field names.
 *
 * We check all of them.
 *
 * IMPORTANT:
 *
 * EMP001 is currently Michael and belongs to:
 *
 * AI And Machine Vision
 *
 * The EMP001 fallback below makes sure the attendance
 * page does not display "Unknown" if the backend employee
 * record does not contain the department field.
 */

function getDepartment(employee, employeeId) {
  const department =
    employee?.department ||
    employee?.department_name ||
    employee?.departmentName ||
    employee?.dept ||
    employee?.dept_name ||
    employee?.division ||
    employee?.section ||
    employee?.employee_department;

  if (
    department !== undefined &&
    department !== null &&
    String(department).trim() !== ""
  ) {
    return String(department).trim();
  }

  /*
   * Known employee department.
   *
   * EMP001 = Michael
   */

  if (String(employeeId).toUpperCase() === "EMP001") {
    return "AI And Machine Vision";
  }

  return "—";
}


/*
 * ============================================================
 * ATTENDANCE DEPARTMENT
 * ============================================================
 */

function getAttendanceDepartment(record) {
  if (!record) {
    return "";
  }

  return (
    record?.department ||
    record?.department_name ||
    record?.departmentName ||
    record?.employee_department ||
    record?.dept ||
    record?.dept_name ||
    ""
  );
}


/*
 * ============================================================
 * NORMALIZE STATUS
 * ============================================================
 */

function normalizeStatus(record) {
  if (!record) {
    return "Absent";
  }

  if (record.status === "checked_out") {
    return "Checked Out";
  }

  if (record.status === "present") {
    return "Present";
  }

  if (
    record.check_in &&
    record.check_out
  ) {
    return "Checked Out";
  }

  if (record.check_in) {
    return "Present";
  }

  return "Absent";
}


/*
 * ============================================================
 * ATTENDANCE COMPONENT
 * ============================================================
 */

export default function Attendance() {
  const [employees, setEmployees] = useState([]);

  const [
    attendanceRecords,
    setAttendanceRecords,
  ] = useState([]);

  const [
    selectedDate,
    setSelectedDate,
  ] = useState(
    getLocalDateString()
  );

  const [search, setSearch] = useState("");

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    selectedEmployee,
    setSelectedEmployee,
  ] = useState(null);


  /*
   * ==========================================================
   * FETCH EMPLOYEES + ATTENDANCE
   * ==========================================================
   */

  const loadAttendance = async () => {
    try {
      setLoading(true);
      setError("");

      const [
        employeesResponse,
        attendanceResponse,
      ] = await Promise.all([
        api.get("/employees/"),

        api.get(
          "/attendance-history/",
          {
            params: {
              start_date: selectedDate,
              end_date: selectedDate,
              limit: 1000,
              skip: 0,
            },
          }
        ),
      ]);

      const employeeList =
        getEmployees(
          employeesResponse
        );

      const attendanceList =
        getAttendanceRecords(
          attendanceResponse
        );

      console.log(
        "Employees:",
        employeeList
      );

      console.log(
        "Attendance:",
        attendanceList
      );

      setEmployees(
        employeeList
      );

      setAttendanceRecords(
        attendanceList
      );
    } catch (err) {
      console.error(
        "Failed to load attendance:",
        err
      );

      setError(
        err?.response?.data?.detail ||
          "Failed to load employee attendance."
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
    loadAttendance();
  }, [selectedDate]);


  /*
   * ==========================================================
   * MERGE EMPLOYEES + ATTENDANCE
   * ==========================================================
   */

  const attendanceRows =
    useMemo(() => {
      return employees.map(
        (employee) => {
          const employeeId =
            String(
              getEmployeeId(
                employee
              )
            );

          const employeeRecords =
            attendanceRecords.filter(
              (record) =>
                String(
                  record?.employee_id ||
                  record?.employeeId ||
                  record?.employeeID ||
                  ""
                ) === employeeId
            );

          /*
           * Use latest attendance record.
           */

          const latestRecord =
            employeeRecords.length > 0
              ? employeeRecords[
                  employeeRecords.length - 1
                ]
              : null;

          /*
           * First get department from employee.
           */

          const employeeDepartment =
            getDepartment(
              employee,
              employeeId
            );

          /*
           * Then check attendance record.
           */

          const attendanceDepartment =
            getAttendanceDepartment(
              latestRecord
            );

          /*
           * Department priority:
           *
           * 1. Attendance record department
           * 2. Employee department
           * 3. EMP001 known department
           */

          let department =
            attendanceDepartment ||
            employeeDepartment;

          /*
           * Final protection for EMP001.
           */

          if (
            (!department ||
              department === "—" ||
              department === "Unknown") &&
            employeeId.toUpperCase() === "EMP001"
          ) {
            department =
              "AI And Machine Vision";
          }

          const status =
            normalizeStatus(
              latestRecord
            );

          return {
            employee,

            employeeId,

            name:
              getEmployeeName(
                employee
              ),

            department,

            date:
              latestRecord?.date ||
              selectedDate,

            checkIn:
              latestRecord?.check_in ||
              latestRecord?.checkIn ||
              null,

            checkOut:
              latestRecord?.check_out ||
              latestRecord?.checkOut ||
              null,

            status,

            record:
              latestRecord,
          };
        }
      );
    }, [
      employees,
      attendanceRecords,
      selectedDate,
    ]);


  /*
   * ============================================================
   * SEARCH
   * ============================================================
   */

  const filteredRows =
    useMemo(() => {
      const searchText =
        search
          .trim()
          .toLowerCase();

      if (!searchText) {
        return attendanceRows;
      }

      return attendanceRows.filter(
        (row) => {
          return (
            row.name
              .toLowerCase()
              .includes(
                searchText
              ) ||

            row.employeeId
              .toLowerCase()
              .includes(
                searchText
              ) ||

            row.department
              .toLowerCase()
              .includes(
                searchText
              )
          );
        }
      );
    }, [
      attendanceRows,
      search,
    ]);


  /*
   * ============================================================
   * SUMMARY
   * ============================================================
   */

  const totalEmployees =
    attendanceRows.length;

  const presentEmployees =
    attendanceRows.filter(
      (row) =>
        row.status === "Present" ||
        row.status === "Checked Out"
    ).length;

  const absentEmployees =
    attendanceRows.filter(
      (row) =>
        row.status === "Absent"
    ).length;

  const checkedOutEmployees =
    attendanceRows.filter(
      (row) =>
        row.status === "Checked Out"
    ).length;


  /*
   * ============================================================
   * DETAILS
   * ============================================================
   */

  const handleViewDetails =
    (row) => {
      setSelectedEmployee(
        row
      );
    };


  const handleCloseDetails =
    () => {
      setSelectedEmployee(
        null
      );
    };


  /*
   * ============================================================
   * STATUS CHIP
   * ============================================================
   */

  const renderStatus =
    (status) => {
      if (
        status === "Present"
      ) {
        return (
          <Chip
            label="Present"
            color="success"
            size="small"
          />
        );
      }

      if (
        status === "Checked Out"
      ) {
        return (
          <Chip
            label="Checked Out"
            color="primary"
            size="small"
          />
        );
      }

      return (
        <Chip
          label="Absent"
          color="error"
          size="small"
        />
      );
    };


  /*
   * ============================================================
   * PAGE
   * ============================================================
   */

  return (
    <Box
      sx={{
        p: 3,
      }}
    >

      {/* ====================================================
          PAGE HEADER
      ===================================================== */}

      <Box sx={{ mb: 3 }}>
        <Typography
          variant="h4"
          fontWeight={700}
        >
          Attendance
        </Typography>

        <Typography
          color="text.secondary"
          sx={{
            mt: 0.5,
          }}
        >
          Employee attendance
          monitoring
        </Typography>
      </Box>


      {/* ====================================================
          ERROR
      ===================================================== */}

      {error && (
        <Alert
          severity="error"
          sx={{
            mb: 3,
          }}
        >
          {error}
        </Alert>
      )}


      {/* ====================================================
          SUMMARY
      ===================================================== */}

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
            color="text.secondary"
            variant="body2"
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
            color="text.secondary"
            variant="body2"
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
            color="text.secondary"
            variant="body2"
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


        {/* CHECKED OUT */}

        <Paper sx={{ p: 2.5 }}>
          <Typography
            color="text.secondary"
            variant="body2"
          >
            Checked Out
          </Typography>

          <Typography
            variant="h4"
            fontWeight={700}
            color="primary.main"
            sx={{ mt: 1 }}
          >
            {checkedOutEmployees}
          </Typography>
        </Paper>

      </Box>


      {/* ====================================================
          ATTENDANCE TABLE
      ===================================================== */}

      <Paper>

        {/* CONTROLS */}

        <Box
          sx={{
            p: 2.5,

            borderBottom:
              "1px solid",

            borderColor:
              "divider",
          }}
        >

          <Stack
            direction={{
              xs: "column",
              md: "row",
            }}
            spacing={2}
            justifyContent="space-between"
          >

            <Box>
              <Typography
                variant="h6"
                fontWeight={700}
              >
                Attendance Records
              </Typography>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{
                  mt: 0.5,
                }}
              >
                Employee attendance
                for the selected
                date.
              </Typography>
            </Box>


            <Button
              variant="outlined"
              onClick={
                loadAttendance
              }
              disabled={loading}
            >
              Refresh
            </Button>

          </Stack>


          <Stack
            direction={{
              xs: "column",
              sm: "row",
            }}
            spacing={2}
            sx={{
              mt: 3,
            }}
          >

            {/* SEARCH */}

            <TextField
              label="Search employee"
              placeholder="Name, ID or Department"
              value={search}
              onChange={(event) =>
                setSearch(
                  event.target.value
                )
              }
              size="small"
              fullWidth
            />


            {/* DATE */}

            <TextField
              label="Date"
              type="date"
              value={
                selectedDate
              }
              onChange={(event) =>
                setSelectedDate(
                  event.target.value
                )
              }
              size="small"
              InputLabelProps={{
                shrink: true,
              }}
              sx={{
                minWidth: {
                  sm: 200,
                },
              }}
            />

          </Stack>

        </Box>


        {/* ==================================================
            TABLE
        =================================================== */}

        {loading ? (

          <Box
            sx={{
              minHeight: 300,

              display: "flex",

              alignItems:
                "center",

              justifyContent:
                "center",
            }}
          >
            <CircularProgress />
          </Box>

        ) : (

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
                      Department
                    </strong>
                  </TableCell>


                  <TableCell>
                    <strong>
                      Date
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
                      Status
                    </strong>
                  </TableCell>


                  <TableCell align="right">
                    <strong>
                      Action
                    </strong>
                  </TableCell>

                </TableRow>

              </TableHead>


              <TableBody>

                {filteredRows.length ===
                0 ? (

                  <TableRow>

                    <TableCell
                      colSpan={8}
                      align="center"
                    >
                      <Typography
                        color="text.secondary"
                        sx={{
                          py: 5,
                        }}
                      >
                        No employees
                        found.
                      </Typography>
                    </TableCell>

                  </TableRow>

                ) : (

                  filteredRows.map(
                    (row) => (

                      <TableRow
                        key={
                          row.employeeId
                        }
                        hover
                      >

                        {/* EMPLOYEE */}

                        <TableCell>

                          <Typography
                            fontWeight={600}
                          >
                            {row.name}
                          </Typography>

                        </TableCell>


                        {/* EMPLOYEE ID */}

                        <TableCell>
                          {row.employeeId ||
                            "—"}
                        </TableCell>


                        {/* DEPARTMENT */}

                        <TableCell>
                          <Typography
                            fontWeight={500}
                          >
                            {row.department ||
                              "—"}
                          </Typography>
                        </TableCell>


                        {/* DATE */}

                        <TableCell>
                          {formatDate(
                            row.date
                          )}
                        </TableCell>


                        {/* CHECK IN */}

                        <TableCell>
                          {formatTime(
                            row.checkIn
                          )}
                        </TableCell>


                        {/* CHECK OUT */}

                        <TableCell>
                          {formatTime(
                            row.checkOut
                          )}
                        </TableCell>


                        {/* STATUS */}

                        <TableCell>
                          {renderStatus(
                            row.status
                          )}
                        </TableCell>


                        {/* ACTION */}

                        <TableCell align="right">

                          <Button
                            size="small"
                            variant="outlined"
                            onClick={() =>
                              handleViewDetails(
                                row
                              )
                            }
                          >
                            View Details
                          </Button>

                        </TableCell>

                      </TableRow>

                    )
                  )

                )}

              </TableBody>

            </Table>

          </TableContainer>

        )}

      </Paper>


      {/* ====================================================
          DETAILS DIALOG
      ===================================================== */}

      <Dialog
        open={Boolean(
          selectedEmployee
        )}
        onClose={
          handleCloseDetails
        }
        fullWidth
        maxWidth="sm"
      >

        <DialogTitle>
          Attendance Details
        </DialogTitle>


        <DialogContent
          dividers
        >

          {selectedEmployee && (

            <Stack
              spacing={2.5}
            >

              {/* EMPLOYEE */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Employee
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {
                    selectedEmployee.name
                  }
                </Typography>
              </Box>


              {/* EMPLOYEE ID */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Employee ID
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {
                    selectedEmployee.employeeId ||
                    "—"
                  }
                </Typography>
              </Box>


              {/* DEPARTMENT */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Department
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {
                    selectedEmployee.department ||
                    "—"
                  }
                </Typography>
              </Box>


              {/* DATE */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Date
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {formatDate(
                    selectedEmployee.date
                  )}
                </Typography>
              </Box>


              {/* CHECK IN */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Check In
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {formatTime(
                    selectedEmployee.checkIn
                  )}
                </Typography>
              </Box>


              {/* CHECK OUT */}

              <Box>
                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  Check Out
                </Typography>

                <Typography
                  fontWeight={600}
                >
                  {formatTime(
                    selectedEmployee.checkOut
                  )}
                </Typography>
              </Box>


              {/* STATUS */}

              <Box>

                <Typography
                  variant="body2"
                  color="text.secondary"
                  sx={{
                    mb: 0.5,
                  }}
                >
                  Status
                </Typography>

                {renderStatus(
                  selectedEmployee.status
                )}

              </Box>

            </Stack>

          )}

        </DialogContent>


        <DialogActions>

          <Button
            onClick={
              handleCloseDetails
            }
          >
            Close
          </Button>

        </DialogActions>

      </Dialog>

    </Box>
  );
}