import React, { useEffect, useMemo, useState } from 'react'
import axios from 'axios'

import {
  Avatar,
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Drawer,
  FormControl,
  FormControlLabel,
  Grid,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Pagination,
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
  Toolbar,
  Typography,
  Alert,
} from '@mui/material'
import { Add, Delete, Edit, GetApp, Visibility, Refresh } from '@mui/icons-material'

// Single-file Employees page with Axios service layer
const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  timeout: 15000,
})

const EmployeesService = {
  list: () => api.get('/employees/').then(r => r.data),
  get: id => api.get(`/employees/${id}`).then(r => r.data),
  attendanceHistory: employee_id => api.get(`/attendance/history`, { params: { employee_id } }).then(r => r.data),
  dashboardStats: () => api.get('/dashboard/statistics').then(r => r.data),
  create: payload => api.post('/employees/', payload).then(r => r.data),
  update: (id, payload) => api.put(`/employees/${id}`, payload).then(r => r.data),
  remove: id => api.delete(`/employees/${id}`).then(r => r.data),
}

function useSnackbar() {
  const [snack, setSnack] = useState({ open: false, message: '', severity: 'info' })
  const open = (message, severity = 'info') => setSnack({ open: true, message, severity })
  const close = () => setSnack(s => ({ ...s, open: false }))
  return { snack, open, close }
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  try {
    return new Date(dateStr).toLocaleDateString()
  } catch {
    return dateStr
  }
}

// Normalize employee profile fields to a consistent shape
function normalizeProfile(p = {}) {
  if (!p) return {}
  const employee_id = p?.employee_id ?? p?.id ?? p?._id ?? p?.empId ?? ''
  const name = p?.employee_name ?? p?.name ?? p?.full_name ?? p?.fullName ?? ''
  const department = p?.department ?? p?.dept ?? p?.department_name ?? ''
  const status = p?.employment_status ?? p?.status ?? (typeof p?.active === 'boolean' ? (p.active ? 'Active' : 'Inactive') : (typeof p?.is_active === 'boolean' ? (p.is_active ? 'Active' : 'Inactive') : ''))
  const lastAttendance = p?.last_attendance ?? p?.lastAttendance ?? p?.last_attended ?? p?.last_check ?? null
  const image = p?.image ?? p?.image_url ?? p?.avatar ?? ''
  const role = p?.role ?? p?.job_title ?? p?.position ?? ''
  return { employee_id, name, department, role, status, lastAttendance, image }
}

function normalizeEmployeeForm(record = {}) {
  if (!record) return {}
  const normalizedProfile = normalizeProfile(record)
  const shift_start = record?.shift_start ?? record?.shiftStart ?? record?.shift_start_time ?? record?.start_shift ?? ''
  const shift_end = record?.shift_end ?? record?.shiftEnd ?? record?.shift_end_time ?? record?.end_shift ?? ''
  const position = record?.position ?? record?.job_title ?? record?.role ?? record?.designation ?? ''
  const attendance_settings = record?.attendance_settings ?? record?.attendanceSettings ?? record?.attendance_policy ?? record?.attendancePolicy ?? null
  const profile_details = record?.profile_details ?? record?.details ?? record?.profileDetails ?? ''
  const active = typeof record?.active === 'boolean' ? record.active : record?.is_active ?? (record?.status === 'Active') ?? true
  return {
    ...normalizedProfile,
    shift_start,
    shift_end,
    position,
    attendance_settings,
    profile_details,
    active,
    image: normalizedProfile.image,
  }
}
  function computeStatsFromHistory(history = []) {
  const windowDays = 30

  if (!history || history.length === 0) {
    return {
      attendance_percentage: 0,
      total_checkins: 0,
      total_checkouts: 0,
      days_present: 0,
      days_absent: windowDays,
      last_attendance: null,
      average_arrival_time: null,
    }
  }

  const isDaily = history.every(
    h => h.date || h.check_in || h.check_out || h.checkIn
  )

  let checkins = []
  let checkouts = []
  let daysSet = new Set()

  if (isDaily) {
    history.forEach(h => {
      const date =
        h.date ||
        (h.check_in
          ? new Date(h.check_in).toISOString().slice(0, 10)
          : h.checkIn
          ? new Date(h.checkIn).toISOString().slice(0, 10)
          : null)

      if (h.check_in || h.checkIn) {
        const ts = h.check_in || h.checkIn
        checkins.push(ts)
        if (date) daysSet.add(date)
      }

      if (h.check_out || h.checkOut) {
        checkouts.push(h.check_out || h.checkOut)
      }
    })
  } else {
    history.forEach(ev => {
      const t = ev.type || ev.event || ''
      const ts =
        ev.timestamp ||
        ev.time ||
        ev.check_in ||
        ev.check_in_time ||
        ev.checkIn

      const dt = ts ? new Date(ts).toISOString().slice(0, 10) : null

      if (/check.?in|in/i.test(t) || ev.check_in || ev.checkIn) {
        if (ts) checkins.push(ts)
        if (dt) daysSet.add(dt)
      } else if (/check.?out|out/i.test(t) || ev.check_out || ev.checkOut) {
        if (ts) checkouts.push(ts)
        if (dt) daysSet.add(dt)
      } else {
        if (ts && dt) daysSet.add(dt)
      }
    })
  }

  const total_checkins = checkins.length
  const total_checkouts = checkouts.length
  const days_present = Math.min(windowDays, daysSet.size)
  const days_absent = Math.max(0, windowDays - days_present)

  const last_attendance_ts = [...checkins, ...checkouts]
    .map(t => new Date(t))
    .filter(Boolean)
    .sort((a, b) => b - a)[0]

  const last_attendance = last_attendance_ts
    ? last_attendance_ts.toISOString()
    : null

  let average_arrival_time = null
  if (checkins.length > 0) {
    const minutes = checkins.map(c => {
      const d = new Date(c)
      return d.getHours() * 60 + d.getMinutes()
    })

    const avg = Math.round(
      minutes.reduce((a, b) => a + b, 0) / minutes.length
    )

    const hh = String(Math.floor(avg / 60)).padStart(2, '0')
    const mm = String(avg % 60).padStart(2, '0')

    average_arrival_time = `${hh}:${mm}`
  }

  const attendance_percentage = Math.round(
    (days_present / windowDays) * 100
  )

  return {
    attendance_percentage,
    total_checkins,
    total_checkouts,
    days_present,
    days_absent,
    last_attendance,
    average_arrival_time,
  }
}
 
// Normalize various backend attendance response shapes into a common UI model
function normalizeAttendanceStats(resp) {
  
  // if response is already a statistics object
  if (!resp) return {
    attendancePercentage: null,
    daysPresent: null,
    daysAbsent: null,
    checkins: null,
    checkouts: null,
    lastAttendance: null,
    averageArrival: null,
  }

  // If array -> treat as history and compute
  if (Array.isArray(resp)) {
    const c = computeStatsFromHistory(resp)
    return {
      attendancePercentage: c.attendance_percentage ?? null,
      daysPresent: c.days_present ?? null,
      daysAbsent: c.days_absent ?? null,
      checkins: c.total_checkins ?? null,
      checkouts: c.total_checkouts ?? null,
      lastAttendance: c.last_attendance ?? null,
      averageArrival: c.average_arrival_time ?? null,
    }
  }

  // If wrapped object, try common keys
  const body = resp?.data ?? resp

  const attendancePercentage = body?.attendance_percentage ?? body?.attendancePercentage ?? body?.attendance_pct ?? body?.attendancePercent ?? null
  const daysPresent = body?.present_days ?? body?.days_present ?? body?.daysPresent ?? body?.presentDays ?? null
  const daysAbsent = body?.absent_days ?? body?.days_absent ?? body?.daysAbsent ?? body?.absentDays ?? null
  const checkins = body?.total_checkins ?? body?.checkins ?? body?.totalCheckins ?? body?.check_in_count ?? null
  const checkouts = body?.total_checkouts ?? body?.checkouts ?? body?.totalCheckouts ?? body?.check_out_count ?? null
  const lastAttendance = body?.last_attendance ?? body?.lastAttendance ?? body?.last_attended ?? body?.last_check ?? null
  const averageArrival = body?.average_arrival_time ?? body?.averageArrival ?? body?.avg_arrival_time ?? body?.avgArrival ?? null



  return {
    attendancePercentage: attendancePercentage ?? null,
    daysPresent: daysPresent ?? null,
    daysAbsent: daysAbsent ?? null,
    checkins: checkins ?? null,
    checkouts: checkouts ?? null,
    lastAttendance: lastAttendance ?? null,
    averageArrival: averageArrival ?? null,
  }
}

export default function Employees() {
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // UI state
  const [searchName, setSearchName] = useState('')
  const [searchId, setSearchId] = useState('')
  const [filterDept, setFilterDept] = useState('')
  const [filterActive, setFilterActive] = useState('')

  const [page, setPage] = useState(1)
  const [rowsPerPage, setRowsPerPage] = useState(10)

  const [selected, setSelected] = useState(null) // profile
  const [statsCache, setStatsCache] = useState({}) // { [employee_id]: stats }
  const [statsLoading, setStatsLoading] = useState(false)
  const [statsError, setStatsError] = useState(null)
  const [attendanceHistory, setAttendanceHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState(null)

  const [formOpen, setFormOpen] = useState(false)
  const [formMode, setFormMode] = useState('add')
  const [formData, setFormData] = useState({
    employee_id: '',
    name: '',
    department: '',
    shift_start: '',
    shift_end: '',
    active: true,
    image: '',
    position: '',
    attendance_settings: null,
    profile_details: '',
  })
  const [formLoading, setFormLoading] = useState(false)
  const [formError, setFormError] = useState(null)

  const [confirmOpen, setConfirmOpen] = useState(false)
  const [deleting, setDeleting] = useState(null)

  const snackbar = useSnackbar()

  useEffect(() => {
    let mounted = true
    setLoading(true)
    EmployeesService.list()
      .then((res) => {
        if (!mounted) return

        console.log("API employees:", res)

        const data =
       Array.isArray(res)
       ? res
       : res?.data ??
        res?.employees ??
        []

  setEmployees(data)

  console.log("Loaded:", data)

  setError(null)

      })
      .finally(() => mounted && setLoading(false))
    return () => (mounted = false)
  }, [])

  const departments = useMemo(() => {
    const s = new Set(employees.map(e => e.department).filter(Boolean))
    return ['All', ...Array.from(s)]
  }, [employees])

  const filtered = useMemo(() => {
    return employees.filter(e => {
      if (searchName && !e.name?.toLowerCase().includes(searchName.toLowerCase())) return false
      if (searchId && !String(e.employee_id || '').toLowerCase().includes(searchId.toLowerCase())) return false
      if (filterDept && filterDept !== 'All' && e.department !== filterDept) return false
      if (filterActive === "active" && e.status !== "active") return false 
      if (filterActive === 'inactive' && e.status !== "inactive") return false
      return true
    })
  }, [employees, searchName, searchId, filterDept, filterActive])

  const pageCount = Math.max(1, Math.ceil(filtered.length / rowsPerPage))
  const visibleRows = useMemo(() => {
    const start = (page - 1) * rowsPerPage
    return filtered.slice(start, start + rowsPerPage)
  }, [filtered, page, rowsPerPage])

  const openAdd = () => {
    setFormMode('add')
    setFormData({
      employee_id: '',
      name: '',
      department: '',
      shift_start: '',
      shift_end: '',
      active: true,
      image: '',
      position: '',
      attendance_settings: null,
      profile_details: '',
    })
    setFormOpen(true)
  }

   const openEdit = async employee => {
  setFormMode('edit')
  setFormLoading(true)
  setFormError(null)

  try {
    const id = employee.employee_id

    const payload = {
      employee_id: employee.employee_id,
      name: employee.name,
      department: employee.department,
      role: employee.role || employee.position,
      employment_status: employee.status || employee.employment_status,
      shift_start: employee.shift_start,
      shift_end: employee.shift_end,
      email: employee.email,
      phone: employee.phone,
    }

    const response = await EmployeesService.get(id)

    const record = Array.isArray(response)
      ? response[0]
      : response?.employee || response?.data || response

    const normalized = normalizeEmployeeForm(record || employee)

    setFormData({
      ...normalized,
      id,
    })

    setFormOpen(true)
    } catch (err) {
      const message = err?.response?.data?.detail || err?.message || 'Failed to load employee record'
      setFormError(message)
      snackbar.open(message, 'error')
    } finally {
      setFormLoading(false)
    }
  }
      const submitForm = async () => {
  if (!formData.employee_id || !formData.name) {
    return snackbar.open(
      "Employee ID and name are required",
      "warning"
    )
  }

  try {
    const payload = {
      employee_id: formData.employee_id,
      name: formData.name,
      role: formData.role || "Employee",
      department: formData.department || "General",
      email:
        formData.email ||
        `${formData.employee_id}@company.com`,

      status: formData.active
        ? "active"
        : "inactive",

      shift_start:
        formData.shift_start || "09:00",

      shift_end:
        formData.shift_end || "17:00",

      image: formData.image || "",
      profile_details:
        formData.profile_details || ""
    }

    if (formMode === "add") {
      console.log("Sending:", payload)

       try {
  console.log("FINAL PAYLOAD:", payload)

  const result =
    await EmployeesService.create(payload)

  console.log("SUCCESS:", result)

  snackbar.open(
    "Employee added",
    "success"
  )

} catch (err) {
  console.log(
    "BACKEND ERROR:",
    err.response?.data
  )

  throw err
}

    } else {
      await EmployeesService.update(
        formData.employee_id,
        payload
      )

      snackbar.open(
        "Employee updated",
        "success"
      )
    }

    // Refresh table
    const refreshed =
      await EmployeesService.list()

    const employeesData =
      Array.isArray(refreshed)
        ? refreshed
        : refreshed?.employees ||
          refreshed?.data ||
          []

    setEmployees(employeesData)

    setFormOpen(false)

  } catch (err) {
    console.error(err)

    const message =
      err?.response?.data?.detail?.[0]?.msg ||
      err?.response?.data?.message ||
      err?.message ||
      "Failed to save"

    snackbar.open(
      message,
      "error"
    )
  }
}
  const confirmDelete = employee => {
    setDeleting(employee)
    setConfirmOpen(true)
  }

  const performDelete = async () => {
    if (!deleting) return
    try {
      await EmployeesService.remove( deleting.employee_id)
      snackbar.open('Employee deleted', 'success')
      setEmployees(es => es.filter(e =>e.employee_id !== deleting.employee_id ))
    } catch (err) {
      snackbar.open(err?.message || 'Delete failed', 'error')
    } finally {
      setConfirmOpen(false)
      setDeleting(null)
    }
  }

  const viewProfile = async employee => {
    try {
      const id = employee.employee_id || employee._id
      const employeeId = employee.employee_id || employee._id
      setAttendanceHistory([])
      setHistoryLoading(true)
      setHistoryError(null)

      try {
        const profile = await EmployeesService.get(id)
        const profileObj = Array.isArray(profile) ? profile[0] : profile?.employee || profile?.data || profile
        setSelected(normalizeProfile(profileObj || employee))
      } catch {
        setSelected(normalizeProfile(employee))
      }
      let historyData = []

      try {
        const historyRaw = await EmployeesService.attendanceHistory(employeeId)
        const historyData = Array.isArray(historyRaw) ? historyRaw : historyRaw?.data || historyRaw?.history || []
        setAttendanceHistory(historyData)
      } catch (err) {
        setHistoryError(err?.message || 'Failed to load attendance history')
      } finally {
        setHistoryLoading(false)
      }

      fetchStatsCached(employeeId, historyData)
    } catch (err) {
      snackbar.open('Could not load profile', 'error')
    }
  }

  // Fetch attendance stats and cache
  const fetchStatsCached = async (employeeId) => {
    if (!employeeId) return
    const key = String(employeeId)
    if (statsCache[key]) return // cached
    setStatsLoading(true)
    setStatsError(null)
    try {
        // fetch history (may return array or wrapped object)
        const historyData = await EmployeesService.attendanceHistory(employeeId).catch(() => null)
        const histData = Array.isArray(historyData) ? historyData : historyData?.data || historyData?.history || []

        // normalize history-derived stats
        const histStats = normalizeAttendanceStats(histData)

        // Optionally fetch dashboard-level stats and merge if relevant
        const dbStatsRaw = await EmployeesService.dashboardStats().catch(() => null)
        let merged = { ...histStats }
        if (dbStatsRaw) {
          const byId = dbStatsRaw?.by_employee || dbStatsRaw?.employees || dbStatsRaw?.data || null
          if (byId) {
            const item = Array.isArray(byId) ? byId.find(i => (i.employee_id == employeeId || i._id == employeeId || i.id == employeeId)) : byId[employeeId]
            if (item) {
              const dbNorm = normalizeAttendanceStats(item)
              merged = { ...merged, ...dbNorm }
            }
          }
        }

        setStatsCache(prev => ({ ...prev, [key]: merged }))
    } catch (err) {
      setStatsError(err?.message || 'Failed to load attendance stats')
    } finally {
      setStatsLoading(false)
    }
  }

  const exportCSV = () => {
    const headers = ['employee_id', 'name', 'department', 'active', 'registered_at']
    const rows = employees.map(e => headers.map(h => JSON.stringify(e[h] ?? '')).join(','))
    const csv = [headers.join(','), ...rows].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `employees_${Date.now()}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  const exportPDF = () => {
    const html = `
      <html><head><title>Employees</title></head><body>
      <h2>Employees</h2>
      <table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
        <thead><tr><th>ID</th><th>Name</th><th>Department</th><th>Active</th><th>Registered</th></tr></thead>
        <tbody>
          ${employees
            .map(e => `<tr><td>${e.employee_id||''}</td><td>${e.name||''}</td><td>${e.department||''}</td><td>${e.active? 'Yes':'No'}</td><td>${formatDate(e.registered_at)}</td></tr>`)
            .join('')}
        </tbody>
      </table>
      </body></html>`
    const w = window.open('', '_blank')
    if (!w) return snackbar.open('Popup blocked', 'error')
    w.document.write(html)
    w.document.close()
    w.focus()
    w.print()
  }

  return (
    <Box p={2}>
      <Paper elevation={2}>
        <Toolbar sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
          <Typography variant="h6" sx={{ flex: 1 }}>Employees</Typography>
          <TextField size="small" label="Search name" value={searchName} onChange={e => setSearchName(e.target.value)} />
          <TextField size="small" label="Search ID" value={searchId} onChange={e => setSearchId(e.target.value)} />
          <FormControl size="small" sx={{ minWidth: 140 }}>
            <InputLabel>Department</InputLabel>
            <Select value={filterDept || 'All'} label="Department" onChange={e => setFilterDept(e.target.value)}>
              {departments.map(d => (
                <MenuItem key={d} value={d}>{d}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 140 }}>
            <InputLabel>Status</InputLabel>
            <Select value={filterActive} label="Status" onChange={e => setFilterActive(e.target.value)}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="inactive">Inactive</MenuItem>
            </Select>
          </FormControl>
          <Stack direction="row" spacing={1}>
            <Button variant="contained" startIcon={<Add />} onClick={openAdd}>Add</Button>
            <Button variant="outlined" startIcon={<GetApp />} onClick={exportCSV}>CSV</Button>
            <Button variant="outlined" startIcon={<GetApp />} onClick={exportPDF}>PDF</Button>
          </Stack>
        </Toolbar>

        <Divider />

        <Box p={2}>
          {loading ? (
             <Box
      sx={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        minHeight: 200,
      }}
    >
      <CircularProgress />
    </Box>
  ) : error ? (
            
    
          
            <Alert severity="error">{error}</Alert>
          ) : employees.length === 0 ? (
            <Box
             sx={{
             textAlign: "center",
             p: 6
          }}
        >
           <Typography>
              No employees yet. Click Add to create one.
           </Typography>
          </Box>
          ) : (
            <>
              <TableContainer component={Paper} variant="outlined">
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Avatar</TableCell>
                      <TableCell>Employee ID</TableCell>
                      <TableCell>Name</TableCell>
                      <TableCell>Department</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Registered</TableCell>
                      <TableCell align="right">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {visibleRows.map(emp => (
                      <TableRow key={emp._id || emp.employee_id} hover>
                        <TableCell>
                          <Avatar src={emp.image} alt={emp.name}>{!emp.image && (emp.name || '').charAt(0)}</Avatar>
                        </TableCell>
                        <TableCell>{emp.employee_id}</TableCell>
                        <TableCell>{emp.name}</TableCell>
                        <TableCell>{emp.department || '-'}</TableCell>
                        <TableCell> {emp.status || emp.employment_status || 'Active'}
                        </TableCell>
                                    
                        <TableCell>{formatDate(emp.registered_at)}</TableCell>
                        <TableCell align="right">
                          <IconButton size="small" onClick={() => viewProfile(emp)} title="View">
                            <Visibility fontSize="small" />
                          </IconButton>
                          <IconButton size="small" onClick={() => openEdit(emp)} title="Edit">
                            <Edit fontSize="small" />
                          </IconButton>
                          <IconButton size="small" onClick={() => confirmDelete(emp)} title="Delete">
                            <Delete fontSize="small" />
                          </IconButton>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>

              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 2 }}>
                <Typography variant="body2">Showing {filtered.length} employees</Typography>
                <Pagination
                  count={pageCount}
                  page={page}
                  onChange={(e, v) => setPage(v)}
                  color="primary"
                />
              </Box>
            </>
          )}
        </Box>
      </Paper>

      {/* Form Dialog */}
      <Dialog open={formOpen} onClose={() => setFormOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{formMode === 'add' ? 'Add Employee' : 'Edit Employee'}</DialogTitle>
        <DialogContent>
          {formLoading ? (
            <Box display="flex" justifyContent="center" p={4}><CircularProgress /></Box>
          ) : (
            <>
              {formError && <Alert severity="error" sx={{ mb: 2 }}>{formError}</Alert>}
              <Grid container spacing={2} sx={{ mt: 1 }}>
                 <Grid size={{ xs: 12, md: 6 }}>
                  <TextField
                    label="Employee ID"
                    fullWidth
                    required
                    value={formData.employee_id}
                    onChange={e => setFormData({ ...formData, employee_id: e.target.value })}
                  />
                </Grid>
                <Grid size={{ xs: 12, md: 6 }}>
                  <TextField label="Name" fullWidth required value={formData.name} onChange={e => setFormData({ ...formData, name: e.target.value })} />
                </Grid>
                <Grid size={{ xs: 12, md: 6 }}>
                  <TextField label="Department" fullWidth value={formData.department} onChange={e => setFormData({ ...formData, department: e.target.value })} />
                </Grid>
                <Grid size={{ xs: 12, md: 6 }}>
                  <TextField label="Position" fullWidth value={formData.position || ''} onChange={e => setFormData({ ...formData, position: e.target.value })} />
                </Grid>
                <Grid size={{ xs: 12, md: 4 }}>
                  <TextField label="Shift start" type="time" fullWidth value={formData.shift_start || ""} onChange={e => setFormData({ ...formData, shift_start: e.target.value })} slotProps={{ inputLabel: { shrink: true } }} />
                </Grid>
                <Grid size={{ xs: 6, md: 3 }}>
                  <TextField label="Shift end" type="time" fullWidth value={formData.shift_end  || ""} onChange={e => setFormData({ ...formData, shift_end: e.target.value })} slotProps={{ inputLabel: { shrink: true } }} />
                </Grid>
                <Grid size={{ xs: 12, md: 6 }}>
                  <FormControlLabel control={<Switch checked={formData.active} onChange={e => setFormData({ ...formData, active: e.target.checked })} />} label="Active" />
                </Grid>
                <Grid size={{ xs: 12 }}>
                  <TextField label="Image URL" fullWidth value={formData.image} onChange={e => setFormData({ ...formData, image: e.target.value })} />
                </Grid>
                <Grid size={{ xs: 12 }}>
                  <TextField label="Profile details" fullWidth multiline minRows={3} value={formData.profile_details || ''} onChange={e => setFormData({ ...formData, profile_details: e.target.value })} />
                </Grid>
              </Grid>
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setFormOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={submitForm} disabled={formLoading}>{formMode === 'add' ? 'Create' : 'Save'}</Button>
        </DialogActions>
      </Dialog>

      {/* Profile Drawer */}
      <Drawer anchor="right" open={!!selected} onClose={() => setSelected(null)}>
        <Box width={{ xs: 320, sm: 520 }} p={2}>
          {selected ? (
            <>
              <Box sx={{ display: 'flex', gap: 2, alignItems: 'center', justifyContent: 'space-between' }}>
                <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                  <Avatar src={selected.image} sx={{ width: 72, height: 72 }}>{!selected.image && (selected.name || '').charAt(0)}</Avatar>
                  <Box>
                    <Typography variant="h6">{selected.name}</Typography>
                    <Typography variant="body2"> ID: {selected.employee_id}</Typography>
                    <Typography variant="body2">Department: {selected.department || '-'}</Typography>
                    <Typography variant="body2">Role: {selected.role || '-'}</Typography>
                    <Typography variant="body2">Status: {selected?.status ?? (selected?.active ? 'Active' : 'Inactive')}</Typography>
                  </Box>
                </Box>
                <Box>
                  <IconButton onClick={() => {
                    const key = String(selected.employee_id || selected._id)
                    setStatsCache(prev => {
                      const copy = { ...prev }
                      delete copy[key]
                      return copy
                    })
                    fetchStatsCached(selected.employee_id || selected._id)
                  }} title="Refresh stats"><Refresh /></IconButton>
                </Box>
              </Box>

              <Divider sx={{ my: 2 }} />

              {/* Attendance statistics */}
              {statsLoading ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}><CircularProgress /></Box>
              ) : statsError ? (
                <Alert severity="error">{statsError}</Alert>
              ) : (
                <>
                  <Grid container spacing={2}>
                    {(() => {
                      const key = String(selected.employee_id || selected._id)
                      const stats = statsCache[key] || {}
                      return (
                        <>
                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Attendance (30d)</Typography>
                              <Typography variant="h6">{stats.attendancePercentage ?? '-'}{stats.attendancePercentage != null ? '%' : ''}</Typography>
                            </Paper>
                          </Grid>
                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Total check-ins</Typography>
                              <Typography variant="h6">{stats.checkins ?? '-'}</Typography>
                            </Paper>
                          </Grid>
                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Total check-outs</Typography>
                              <Typography variant="h6">{stats.checkouts ?? '-'}</Typography>
                            </Paper>
                          </Grid>

                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Days present</Typography>
                              <Typography variant="h6">{stats.daysPresent ?? '-'}</Typography>
                            </Paper>
                          </Grid>
                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Days absent</Typography>
                              <Typography variant="h6">{stats.daysAbsent ?? '-'}</Typography>
                            </Paper>
                          </Grid>
                          <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Avg arrival</Typography>
                              <Typography variant="h6">{stats.averageArrival ?? '-'}</Typography>
                            </Paper>
                          </Grid>

                          <Grid size={{ xs: 12 }}>
                            <Paper variant="outlined" sx={{ p: 2 }}>
                              <Typography variant="caption" color="text.secondary">Last attendance</Typography>
                              <Typography variant="body2">{stats.lastAttendance ? new Date(stats.lastAttendance).toLocaleString() : '-'}</Typography>
                            </Paper>
                          </Grid>
                        </>
                      )
                    })()}
                  </Grid>
                </>
              )}

              <Box mt={3}>
                <Typography variant="subtitle1" sx={{ mb: 1 }}>Attendance History</Typography>
                {historyLoading ? (
                  <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}><CircularProgress size={24} /></Box>
                ) : historyError ? (
                  <Alert severity="error">{historyError}</Alert>
                ) : attendanceHistory.length === 0 ? (
                  <Typography color="text.secondary">No attendance history found for this employee.</Typography>
                ) : (
                  <TableContainer component={Paper} variant="outlined">
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Date</TableCell>
                          <TableCell>Check In</TableCell>
                          <TableCell>Check Out</TableCell>
                          <TableCell>Status</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {attendanceHistory.map((record, index) => (
                          <TableRow key={record.attendance_id || `${record.date}-${index}`}>
                            <TableCell>{record.date ? formatDate(record.date) : '-'}</TableCell>
                            <TableCell>{record.check_in || '-'}</TableCell>
                            <TableCell>{record.check_out || '-'}</TableCell>
                            <TableCell>{record.status || '-'}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                )}
              </Box>

              <Box mt={2} display="flex" gap={1} justifyContent="flex-end">
                <Button onClick={() => { openEdit(selected) }}>Edit</Button>
                <Button color="error" onClick={() => { confirmDelete(selected) }}>Delete</Button>
              </Box>
            </>
          ) : (
            <Box p={2}><CircularProgress /></Box>
          )}
        </Box>
      </Drawer>

      {/* Confirm Delete Dialog */}
      <Dialog open={confirmOpen} onClose={() => setConfirmOpen(false)}>
        <DialogTitle>Delete employee</DialogTitle>
        <DialogContent>
          <Typography>Are you sure you want to delete <strong>{deleting?.name}</strong>?</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmOpen(false)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={performDelete}>Delete</Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar */}
      <Snackbar open={snackbar.snack.open} autoHideDuration={4000} onClose={snackbar.close} anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}>
        <Alert onClose={snackbar.close} severity={snackbar.snack.severity} sx={{ width: '100%' }}>{snackbar.snack.message}</Alert>
      </Snackbar>
    </Box>
  )
}