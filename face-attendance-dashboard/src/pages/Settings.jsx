import React, { useEffect, useState } from "react";

import {
  Box,
  Typography,
  Paper,
  TextField,
  Switch,
  Button,
  Divider,
  Alert,
  CircularProgress,
  Stack,
} from "@mui/material";


const API_URL = "http://localhost:8000";


function Settings() {

  // ==========================================================
  // STATE
  // ==========================================================

  const [systemName, setSystemName] = useState(
    "Face Attendance System"
  );

  const [recognitionEnabled, setRecognitionEnabled] =
    useState(true);

  const [notificationsEnabled, setNotificationsEnabled] =
    useState(true);

  const [loading, setLoading] = useState(true);

  const [saving, setSaving] = useState(false);

  const [message, setMessage] = useState("");

  const [error, setError] = useState("");


  // ==========================================================
  // LOAD SETTINGS
  // ==========================================================

  useEffect(() => {

    loadSettings();

  }, []);


  const loadSettings = async () => {

    try {

      setLoading(true);

      setError("");

      const response = await fetch(
        `${API_URL}/settings/`
      );

      if (!response.ok) {

        throw new Error(
          `HTTP ${response.status}`
        );

      }

      const result = await response.json();

      if (result.status !== "success") {

        throw new Error(
          "Invalid server response"
        );

      }

      const data = result.data || {};


      // ------------------------------------------------------
      // SYSTEM NAME
      // ------------------------------------------------------

      if (
        data.system_name &&
        data.system_name.value !== undefined
      ) {

        setSystemName(
          String(data.system_name.value)
        );

      }


      // ------------------------------------------------------
      // FACE RECOGNITION
      // ------------------------------------------------------

      if (
        data.recognition_enabled &&
        data.recognition_enabled.value !== undefined
      ) {

        setRecognitionEnabled(
          Boolean(
            data.recognition_enabled.value
          )
        );

      }


      // ------------------------------------------------------
      // NOTIFICATIONS
      // ------------------------------------------------------

      if (
        data.notifications_enabled &&
        data.notifications_enabled.value !== undefined
      ) {

        setNotificationsEnabled(
          Boolean(
            data.notifications_enabled.value
          )
        );

      }

    } catch (err) {

      console.error(
        "Failed to load settings:",
        err
      );

      setError(
        "Could not load settings from the server."
      );

    } finally {

      setLoading(false);

    }

  };


  // ==========================================================
  // SAVE ONE SETTING
  // ==========================================================

  const saveSetting = async (
    key,
    value,
    description
  ) => {

    const response = await fetch(
      `${API_URL}/settings/${key}`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          value,
          description,
        }),
      }
    );


    if (!response.ok) {

      let errorMessage =
        `HTTP ${response.status}`;

      try {

        const errorData =
          await response.json();

        if (errorData.detail) {

          errorMessage =
            errorData.detail;

        }

      } catch {
        // Ignore JSON parsing errors
      }


      throw new Error(
        `${key}: ${errorMessage}`
      );

    }


    return response.json();

  };


  // ==========================================================
  // SAVE ALL SETTINGS
  // ==========================================================

  const handleSave = async () => {

    if (!systemName.trim()) {

      setError(
        "System name cannot be empty."
      );

      return;

    }


    try {

      setSaving(true);

      setMessage("");

      setError("");


      // ------------------------------------------------------
      // SAVE SYSTEM NAME
      // ------------------------------------------------------

      await saveSetting(
        "system_name",
        systemName.trim(),
        "System display name"
      );


      // ------------------------------------------------------
      // SAVE FACE RECOGNITION
      // ------------------------------------------------------

      await saveSetting(
        "recognition_enabled",
        recognitionEnabled,
        "Enable or disable face recognition"
      );


      // ------------------------------------------------------
      // SAVE NOTIFICATIONS
      // ------------------------------------------------------

      await saveSetting(
        "notifications_enabled",
        notificationsEnabled,
        "Enable or disable attendance notifications"
      );


      setMessage(
        "Settings saved successfully."
      );

    } catch (err) {

      console.error(
        "Failed to save settings:",
        err
      );

      setError(
        err.message ||
        "Failed to save settings. Check the backend."
      );

    } finally {

      setSaving(false);

    }

  };


  // ==========================================================
  // LOADING SCREEN
  // ==========================================================

  if (loading) {

    return (
      <Box
        sx={{
          p: 3,
          display: "flex",
          alignItems: "center",
          gap: 2,
        }}
      >

        <CircularProgress size={24} />

        <Typography>
          Loading settings...
        </Typography>

      </Box>
    );

  }


  // ==========================================================
  // PAGE
  // ==========================================================

  return (

    <Box
      sx={{
        p: 3,
        maxWidth: 900,
        mx: "auto",
      }}
    >

      {/* =====================================================
          PAGE TITLE
      ====================================================== */}

      <Typography
        variant="h4"
        sx={{
          fontWeight: 700,
          mb: 3,
        }}
      >
        System Settings
      </Typography>


      {/* =====================================================
          SUCCESS MESSAGE
      ====================================================== */}

      {message && (

        <Alert
          severity="success"
          onClose={() => setMessage("")}
          sx={{
            mb: 3,
          }}
        >
          {message}
        </Alert>

      )}


      {/* =====================================================
          ERROR MESSAGE
      ====================================================== */}

      {error && (

        <Alert
          severity="error"
          onClose={() => setError("")}
          sx={{
            mb: 3,
          }}
        >
          {error}
        </Alert>

      )}


      {/* =====================================================
          SETTINGS CARD
      ====================================================== */}

      <Paper
        elevation={3}
        sx={{
          p: 4,
          borderRadius: 3,
        }}
      >

        {/* ===================================================
            GENERAL SETTINGS
        ==================================================== */}

        <Typography
          variant="h6"
          sx={{
            fontWeight: 600,
            mb: 1,
          }}
        >
          General Settings
        </Typography>


        <Typography
          variant="body2"
          color="text.secondary"
          sx={{
            mb: 3,
          }}
        >
          Configure the basic information for your
          attendance system.
        </Typography>


        <TextField
          fullWidth
          label="System Name"
          value={systemName}
          onChange={(event) =>
            setSystemName(
              event.target.value
            )
          }
          placeholder="Face Attendance System"
          disabled={saving}
        />


        {/* ===================================================
            DIVIDER
        ==================================================== */}

        <Divider
          sx={{
            my: 4,
          }}
        />


        {/* ===================================================
            RECOGNITION SETTINGS
        ==================================================== */}

        <Typography
          variant="h6"
          sx={{
            fontWeight: 600,
            mb: 1,
          }}
        >
          Recognition Settings
        </Typography>


        <Typography
          variant="body2"
          color="text.secondary"
          sx={{
            mb: 3,
          }}
        >
          Control face recognition and attendance
          notification behavior.
        </Typography>


        <Stack spacing={2}>

          {/* ================================================
              FACE RECOGNITION
          ================================================= */}

          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              p: 2,
              border: "1px solid",
              borderColor: "divider",
              borderRadius: 2,
            }}
          >

            <Box>

              <Typography
                fontWeight={600}
              >
                Enable Face Recognition
              </Typography>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{
                  mt: 0.5,
                }}
              >
                Allow the system to identify
                employees using face recognition.
              </Typography>

            </Box>


            <Switch
              checked={recognitionEnabled}
              onChange={(event) =>
                setRecognitionEnabled(
                  event.target.checked
                )
              }
              disabled={saving}
              color="primary"
            />

          </Box>


          {/* ================================================
              ATTENDANCE NOTIFICATIONS
          ================================================= */}

          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              p: 2,
              border: "1px solid",
              borderColor: "divider",
              borderRadius: 2,
            }}
          >

            <Box>

              <Typography
                fontWeight={600}
              >
                Enable Attendance Notifications
              </Typography>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{
                  mt: 0.5,
                }}
              >
                Send notifications when attendance
                events are recorded.
              </Typography>

            </Box>


            <Switch
              checked={notificationsEnabled}
              onChange={(event) =>
                setNotificationsEnabled(
                  event.target.checked
                )
              }
              disabled={saving}
              color="primary"
            />

          </Box>

        </Stack>


        {/* ===================================================
            SAVE
        ==================================================== */}

        <Box
          sx={{
            display: "flex",
            justifyContent: "flex-end",
            mt: 4,
          }}
        >

          <Button
            variant="contained"
            size="large"
            onClick={handleSave}
            disabled={saving}
            sx={{
              minWidth: 150,
            }}
          >

            {saving ? (
              <>
                <CircularProgress
                  size={20}
                  color="inherit"
                  sx={{
                    mr: 1,
                  }}
                />

                Saving...
              </>
            ) : (
              "Save Settings"
            )}

          </Button>

        </Box>

      </Paper>

    </Box>

  );
}


export default Settings;