import React, { useEffect, useState } from "react";

import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import Typography from "@mui/material/Typography";
import Chip from "@mui/material/Chip";
import Grid from "@mui/material/Grid";
import Divider from "@mui/material/Divider";
import Stack from "@mui/material/Stack";
import Paper from "@mui/material/Paper";
import Button from "@mui/material/Button";

import {
  Videocam as VideocamIcon,
  Refresh,
} from "@mui/icons-material";

const API_BASE_URL = "http://127.0.0.1:8000";

export default function LiveRecognition() {
  const [cameraStatus, setCameraStatus] = useState("Initializing");
  const [systemStatus, setSystemStatus] = useState("Checking...");
  const [aiStatus, setAiStatus] = useState("Loading");

  const [cameraId, setCameraId] = useState(null);
  const [cameraName, setCameraName] = useState("Laptop Webcam");
  const [streamUrl, setStreamUrl] = useState(null);

  const [error, setError] = useState("");
  const [lastUpdate, setLastUpdate] = useState(null);
  const [loading, setLoading] = useState(false);

  /* ---------------------------------------------------------------------- */
  /* TIME                                                                    */
  /* ---------------------------------------------------------------------- */

  const formatZimbabweTime = (value) => {
    if (!value) return "Not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return "Not available";
    }

    return new Intl.DateTimeFormat("en-ZW", {
      timeZone: "Africa/Harare",
      dateStyle: "medium",
      timeStyle: "medium",
    }).format(date);
  };

  /* ---------------------------------------------------------------------- */
  /* SYSTEM STATUS                                                           */
  /* ---------------------------------------------------------------------- */

  const loadSystemStatus = async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/live/status`,
        {
          cache: "no-store",
        }
      );

      if (!response.ok) {
        throw new Error("Backend unavailable");
      }

      const data = await response.json();

      console.log("LIVE STATUS:", data);

      if (data?.system === "ready") {
        setSystemStatus("Online");

        setAiStatus(
          data?.recognition === "enabled"
            ? "Ready"
            : "Disabled"
        );
      } else {
        setSystemStatus("Offline");
        setAiStatus("Error");
      }

      setError("");
    } catch (err) {
      console.error("System status error:", err);

      setSystemStatus("Offline");
      setAiStatus("Error");
      setError("Backend unavailable");
    }
  };

  /* ---------------------------------------------------------------------- */
  /* CAMERA LIST                                                             */
  /* ---------------------------------------------------------------------- */

  const loadCameraList = async () => {
    try {
      setLoading(true);

      const response = await fetch(
        `${API_BASE_URL}/live/list`,
        {
          cache: "no-store",
        }
      );

      if (!response.ok) {
        throw new Error("Unable to load cameras");
      }

      const data = await response.json();

      console.log("LIVE CAMERAS:", data);

      if (
        !data?.cameras ||
        typeof data.cameras !== "object" ||
        Array.isArray(data.cameras)
      ) {
        throw new Error("Invalid camera response");
      }

      const availableCameraIds = Object.keys(data.cameras);

      if (availableCameraIds.length === 0) {
        setCameraStatus("Disconnected");
        setCameraId(null);
        setStreamUrl(null);
        setError("No cameras available");
        return;
      }

      /*
       * Prefer laptop camera.
       */
      const selectedCameraId =
        availableCameraIds.includes("laptop")
          ? "laptop"
          : availableCameraIds[0];

      /*
       * IMPORTANT:
       * Only update the stream URL when the camera actually changes.
       *
       * We don't want to keep rebuilding the stream every few seconds.
       */
      setCameraId((previousId) => {
        if (previousId !== selectedCameraId) {
          return selectedCameraId;
        }

        return previousId;
      });

      const selectedCameraName =
        selectedCameraId === "laptop"
          ? "Laptop Webcam"
          : selectedCameraId;

      setCameraName(selectedCameraName);
      setCameraStatus("Connected");

      const newStreamUrl =
        `${API_BASE_URL}/live/stream/${encodeURIComponent(
          selectedCameraId
        )}`;

      setStreamUrl((previousUrl) => {
        if (previousUrl === newStreamUrl) {
          return previousUrl;
        }

        return newStreamUrl;
      });

      setLastUpdate(new Date().toISOString());
      setError("");
    } catch (err) {
      console.error("Camera list error:", err);

      setCameraStatus("Disconnected");
      setCameraId(null);
      setStreamUrl(null);
      setError(
        err?.message || "Camera not registered"
      );
    } finally {
      setLoading(false);
    }
  };

  /* ---------------------------------------------------------------------- */
  /* INITIALIZE                                                              */
  /* ---------------------------------------------------------------------- */

  const initialize = async () => {
    await Promise.all([
      loadSystemStatus(),
      loadCameraList(),
    ]);
  };

  useEffect(() => {
    initialize();
  }, []);

  /* ---------------------------------------------------------------------- */
  /* STATUS POLLING                                                          */
  /*                                                                          */
  /* IMPORTANT:                                                              */
  /* We poll STATUS only.                                                    */
  /* We DO NOT repeatedly call /live/list because doing so can interfere     */
  /* with the live OpenCV recognition stream.                                */
  /* ---------------------------------------------------------------------- */

  useEffect(() => {
    const interval = setInterval(() => {
      loadSystemStatus();
    }, 10000);

    return () => {
      clearInterval(interval);
    };
  }, []);

  /* ---------------------------------------------------------------------- */
  /* MANUAL REFRESH                                                          */
  /* ---------------------------------------------------------------------- */

  const handleRefresh = async () => {
    await initialize();
  };

  /* ---------------------------------------------------------------------- */
  /* STREAM ERROR                                                            */
  /* ---------------------------------------------------------------------- */

  const handleStreamError = () => {
    console.error(
      "Live recognition stream failed:",
      streamUrl
    );

    setCameraStatus("Disconnected");
    setError("Live recognition stream disconnected");
  };

  const handleStreamLoad = () => {
    console.log(
      "Live recognition stream connected:",
      streamUrl
    );

    setCameraStatus("Connected");
    setError("");
  };

  /* ---------------------------------------------------------------------- */
  /* CHIP COLORS                                                             */
  /* ---------------------------------------------------------------------- */

  const cameraChipColor =
    cameraStatus === "Connected"
      ? "success"
      : cameraStatus === "Disconnected"
        ? "error"
        : "warning";

  const systemChipColor =
    systemStatus === "Online"
      ? "success"
      : systemStatus === "Offline"
        ? "error"
        : "warning";

  const aiChipColor =
    aiStatus === "Ready"
      ? "success"
      : aiStatus === "Error"
        ? "error"
        : "warning";

  /* ---------------------------------------------------------------------- */
  /* RENDER                                                                  */
  /* ---------------------------------------------------------------------- */

  return (
    <Box sx={{ p: { xs: 2, md: 3 } }}>

      {/* ------------------------------------------------------------------ */}
      {/* HEADER                                                              */}
      {/* ------------------------------------------------------------------ */}

      <Box
        sx={{
          mb: 3,
          display: "flex",
          justifyContent: "space-between",
          alignItems: {
            xs: "flex-start",
            md: "center",
          },
          gap: 2,
          flexWrap: "wrap",
        }}
      >
        <Box>
          <Typography
            variant="h4"
            fontWeight={700}
            sx={{ color: "#17324d" }}
          >
            Live Recognition
          </Typography>

          <Typography
            variant="body1"
            sx={{
              color: "#6b7280",
              mt: 1,
            }}
          >
            Real-time face recognition and attendance monitoring
          </Typography>
        </Box>

        <Button
          variant="outlined"
          startIcon={<Refresh />}
          onClick={handleRefresh}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {/* ------------------------------------------------------------------ */}
      {/* SINGLE LIVE STREAM                                                  */}
      {/* ------------------------------------------------------------------ */}

      <Card
        elevation={0}
        sx={{
          borderRadius: 3,
          border: "1px solid #90caf9",
          overflow: "hidden",
          mb: 3,
        }}
      >
        <Box
          sx={{
            height: {
              xs: 300,
              md: 520,
            },
            background: "#000",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            position: "relative",
          }}
        >
          {streamUrl && cameraStatus === "Connected" ? (
            <img
              key={streamUrl}
              src={streamUrl}
              alt={`${cameraName} live recognition`}
              onLoad={handleStreamLoad}
              onError={handleStreamError}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
                display: "block",
                backgroundColor: "#000",
              }}
            />
          ) : (
            <Stack
              spacing={1}
              alignItems="center"
              justifyContent="center"
              sx={{
                color: "#6b7280",
                p: 3,
              }}
            >
              <VideocamIcon
                sx={{
                  fontSize: 64,
                  color: "#1976d2",
                }}
              />

              <Typography variant="body1">
                Camera is offline
              </Typography>

              {error && (
                <Typography
                  variant="caption"
                  sx={{
                    color: "#d32f2f",
                    textAlign: "center",
                  }}
                >
                  {error}
                </Typography>
              )}
            </Stack>
          )}
        </Box>
      </Card>

      {/* ------------------------------------------------------------------ */}
      {/* STATUS CARDS                                                        */}
      {/* ------------------------------------------------------------------ */}

      <Grid
        container
        spacing={3}
        sx={{ mb: 3 }}
      >

        {/* CAMERA */}

        <Grid item xs={12} md={4}>
          <Card
            elevation={0}
            sx={{
              borderRadius: 3,
              border: "1px solid #e5e7eb",
              height: "100%",
            }}
          >
            <CardContent>
              <Stack
                direction="row"
                justifyContent="space-between"
                alignItems="center"
              >
                <Typography
                  variant="h6"
                  sx={{
                    fontWeight: 700,
                    color: "#17324d",
                  }}
                >
                  Camera Status
                </Typography>

                <Chip
                  label={cameraStatus}
                  color={cameraChipColor}
                  size="small"
                  variant="outlined"
                />
              </Stack>

              <Divider sx={{ my: 2 }} />

              <Stack spacing={1.5}>
                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Camera
                  </Typography>

                  <Typography fontWeight={600}>
                    {cameraName}
                  </Typography>
                </Box>

                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Camera ID
                  </Typography>

                  <Typography fontWeight={600}>
                    {cameraId || "N/A"}
                  </Typography>
                </Box>

                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Stream
                  </Typography>

                  <Typography
                    fontWeight={600}
                    sx={{
                      color:
                        cameraStatus === "Connected"
                          ? "success.main"
                          : "error.main",
                    }}
                  >
                    {cameraStatus === "Connected"
                      ? "Active"
                      : "Inactive"}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Grid>

        {/* SYSTEM */}

        <Grid item xs={12} md={4}>
          <Card
            elevation={0}
            sx={{
              borderRadius: 3,
              border: "1px solid #e5e7eb",
              height: "100%",
            }}
          >
            <CardContent>
              <Stack
                direction="row"
                justifyContent="space-between"
                alignItems="center"
              >
                <Typography
                  variant="h6"
                  sx={{
                    fontWeight: 700,
                    color: "#17324d",
                  }}
                >
                  System Status
                </Typography>

                <Chip
                  label={systemStatus}
                  color={systemChipColor}
                  size="small"
                  variant="outlined"
                />
              </Stack>

              <Divider sx={{ my: 2 }} />

              <Stack spacing={1.5}>
                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Backend/API
                  </Typography>

                  <Typography fontWeight={600}>
                    {systemStatus === "Online"
                      ? "Connected"
                      : "Unavailable"}
                  </Typography>
                </Box>

                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    API
                  </Typography>

                  <Typography fontWeight={600}>
                    {API_BASE_URL}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Grid>

        {/* AI */}

        <Grid item xs={12} md={4}>
          <Card
            elevation={0}
            sx={{
              borderRadius: 3,
              border: "1px solid #e5e7eb",
              height: "100%",
            }}
          >
            <CardContent>
              <Stack
                direction="row"
                justifyContent="space-between"
                alignItems="center"
              >
                <Typography
                  variant="h6"
                  sx={{
                    fontWeight: 700,
                    color: "#17324d",
                  }}
                >
                  AI Recognition
                </Typography>

                <Chip
                  label={aiStatus}
                  color={aiChipColor}
                  size="small"
                  variant="outlined"
                />
              </Stack>

              <Divider sx={{ my: 2 }} />

              <Stack spacing={1.5}>
                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Model
                  </Typography>

                  <Typography fontWeight={600}>
                    FaceNet + MTCNN
                  </Typography>
                </Box>

                <Box>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Recognition
                  </Typography>

                  <Typography
                    fontWeight={600}
                    color={
                      aiStatus === "Ready"
                        ? "success.main"
                        : "error.main"
                    }
                  >
                    {aiStatus}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* ------------------------------------------------------------------ */}
      {/* LIVE MONITOR INFORMATION                                            */}
      {/* ------------------------------------------------------------------ */}

      <Paper
        elevation={0}
        sx={{
          p: { xs: 2, md: 3 },
          borderRadius: 3,
          border: "1px solid #d9edf7",
          background:
            "linear-gradient(180deg, #eef9ff, #ffffff)",
          mb: 3,
        }}
      >
        <Stack
          direction={{
            xs: "column",
            sm: "row",
          }}
          alignItems={{
            xs: "flex-start",
            sm: "center",
          }}
          justifyContent="space-between"
          gap={2}
          sx={{ mb: 2 }}
        >
          <Box>
            <Typography
              variant="h5"
              sx={{
                fontWeight: 700,
                color: "#17324d",
              }}
            >
              Live Recognition Monitor
            </Typography>

            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ mt: 0.5 }}
            >
              Attendance is processed by the backend recognition
              stream.
            </Typography>
          </Box>

          <Chip
            label={
              cameraStatus === "Connected"
                ? "Recognition Stream Online"
                : "Recognition Stream Offline"
            }
            color={
              cameraStatus === "Connected"
                ? "success"
                : "error"
            }
          />
        </Stack>

        <Divider sx={{ mb: 3 }} />

        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Stack spacing={2}>
              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Camera
                </Typography>

                <Typography fontWeight={700}>
                  {cameraName}
                </Typography>
              </Box>

              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Camera ID
                </Typography>

                <Typography fontWeight={700}>
                  {cameraId || "N/A"}
                </Typography>
              </Box>

              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Camera State
                </Typography>

                <Typography
                  fontWeight={700}
                  color={
                    cameraStatus === "Connected"
                      ? "success.main"
                      : "error.main"
                  }
                >
                  {cameraStatus}
                </Typography>
              </Box>
            </Stack>
          </Grid>

          <Grid item xs={12} md={6}>
            <Stack spacing={2}>
              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Recognition State
                </Typography>

                <Typography
                  fontWeight={700}
                  color={
                    aiStatus === "Ready"
                      ? "success.main"
                      : "error.main"
                  }
                >
                  {aiStatus}
                </Typography>
              </Box>

              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Backend Camera Control
                </Typography>

                <Typography fontWeight={700}>
                  OpenCV
                </Typography>
              </Box>

              <Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Last API Update
                </Typography>

                <Typography fontWeight={700}>
                  {formatZimbabweTime(lastUpdate)}
                </Typography>
              </Box>

              {error && (
                <Chip
                  label={error}
                  color="error"
                  variant="outlined"
                />
              )}
            </Stack>
          </Grid>
        </Grid>
      </Paper>

      {/* ------------------------------------------------------------------ */}
      {/* API INFORMATION                                                     */}
      {/* ------------------------------------------------------------------ */}

      <Card
        elevation={0}
        sx={{
          borderRadius: 3,
          border: "1px solid #e5e7eb",
        }}
      >
        <CardContent>
          <Typography
            variant="h6"
            sx={{
              fontWeight: 700,
              color: "#17324d",
              mb: 2,
            }}
          >
            Live API
          </Typography>

          <Divider sx={{ mb: 2 }} />

          <Stack spacing={1}>
            <Typography variant="body2">
              <strong>Status:</strong>{" "}
              GET /live/status
            </Typography>

            <Typography variant="body2">
              <strong>Cameras:</strong>{" "}
              GET /live/list
            </Typography>

            <Typography variant="body2">
              <strong>Recognition Stream:</strong>{" "}
              GET /live/stream/
              {cameraId || "camera_id"}
            </Typography>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  );
}