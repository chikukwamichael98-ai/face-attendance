import React from "react";
import {
  Box,
  Typography,
  Paper,
  Grid,
  Button,
} from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import AssessmentIcon from "@mui/icons-material/Assessment";

function Report() {
  return (
    <Box sx={{ p: 3 }}>

      <Typography
        variant="h4"
        sx={{
          fontWeight: 700,
          mb: 3,
        }}
      >
        Attendance Reports
      </Typography>


      <Grid container spacing={3}>

        {/* Total Attendance */}
        <Grid item xs={12} md={4}>
          <Paper
            elevation={3}
            sx={{
              p: 3,
              borderRadius: 3,
            }}
          >
            <AssessmentIcon
              sx={{
                fontSize: 40,
                color: "#1976d2",
              }}
            />

            <Typography variant="h6" sx={{ mt: 2 }}>
              Total Attendance
            </Typography>

            <Typography variant="h4">
              0
            </Typography>

            <Typography color="gray">
              Records generated
            </Typography>
          </Paper>
        </Grid>


        {/* Present Employees */}
        <Grid item xs={12} md={4}>
          <Paper
            elevation={3}
            sx={{
              p: 3,
              borderRadius: 3,
            }}
          >
            <Typography variant="h6">
              Present Today
            </Typography>

            <Typography variant="h4">
              0
            </Typography>

            <Typography color="gray">
              Employees detected
            </Typography>
          </Paper>
        </Grid>


        {/* Absent Employees */}
        <Grid item xs={12} md={4}>
          <Paper
            elevation={3}
            sx={{
              p: 3,
              borderRadius: 3,
            }}
          >
            <Typography variant="h6">
              Absent Today
            </Typography>

            <Typography variant="h4">
              0
            </Typography>

            <Typography color="gray">
              Missing attendance
            </Typography>
          </Paper>
        </Grid>

      </Grid>


      <Paper
        elevation={3}
        sx={{
          mt: 4,
          p: 3,
          borderRadius: 3,
        }}
      >

        <Typography variant="h6" sx={{ mb: 2 }}>
          Generate Attendance Report
        </Typography>

        <Typography color="gray" sx={{ mb: 3 }}>
          Export employee attendance records and recognition logs.
        </Typography>


        <Button
          variant="contained"
          startIcon={<DownloadIcon />}
        >
          Download Report
        </Button>

      </Paper>

    </Box>
  );
}

export default Report;