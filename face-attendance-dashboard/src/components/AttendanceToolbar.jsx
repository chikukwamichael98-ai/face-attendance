import React from "react";

import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Button from "@mui/material/Button";
import TextField from "@mui/material/TextField";
import InputAdornment from "@mui/material/InputAdornment";
import Tooltip from "@mui/material/Tooltip";
import Divider from "@mui/material/Divider";
import Switch from "@mui/material/Switch";
import FormControlLabel from "@mui/material/FormControlLabel";

import {
  Refresh as RefreshIcon,
  Download as DownloadIcon,
  Search as SearchIcon,
} from "@mui/icons-material";


export default function AttendanceToolbar({
  search,
  setSearch,
  autoRefresh,
  setAutoRefresh,
  onRefresh,
  onExport,
}) {

  return (
    <Paper
      elevation={0}
      sx={{
        borderRadius: 3,
        border: "1px solid",
        borderColor: "divider",
        backgroundColor: "background.paper",
        p: 2,
        mb: 3,
      }}
    >

      <Stack
        direction={{
          xs: "column",
          md: "row",
        }}
        spacing={2}
        alignItems="center"
      >

        <TextField
          size="small"
          placeholder="Search employee..."
          value={search || ""}
          onChange={(e) => setSearch(e.target.value)}
          sx={{
            minWidth: 280,
          }}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon />
              </InputAdornment>
            ),
          }}
        />


        <Stack
          direction="row"
          spacing={1}
          alignItems="center"
        >

          <Tooltip title="Refresh attendance">
            <Button
              variant="outlined"
              startIcon={<RefreshIcon />}
              onClick={onRefresh}
            >
              Refresh
            </Button>
          </Tooltip>


          <Tooltip title="Export report">
            <Button
              variant="contained"
              startIcon={<DownloadIcon />}
              onClick={onExport}
            >
              Export
            </Button>
          </Tooltip>


          <Divider
            orientation="vertical"
            flexItem
          />


          <FormControlLabel
            label="Auto refresh"
            control={
              <Switch
                checked={autoRefresh}
                onChange={(e) =>
                  setAutoRefresh(e.target.checked)
                }
              />
            }
          />

        </Stack>

      </Stack>

    </Paper>
  );
}