import AppBar from "@mui/material/AppBar";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import Box from "@mui/material/Box";
import Avatar from "@mui/material/Avatar";
import Chip from "@mui/material/Chip";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Badge from "@mui/material/Badge";

import {
  Face,
  Notifications,
  CameraAlt,
  Wifi,
} from "@mui/icons-material";


export default function Navbar() {

  return (

    <AppBar
      position="static"
      elevation={0}
      sx={{
        background:"#ffffff",
        color:"#1f2937",
        borderBottom:"1px solid #e5e7eb",
      }}
    >

      <Toolbar
        sx={{
          minHeight:"75px",
          display:"flex",
          justifyContent:"space-between",
        }}
      >


        {/* BRAND SECTION */}

        <Box
          sx={{
            display:"flex",
            alignItems:"center",
            gap:2,
          }}
        >

          <Box
            sx={{
              width:50,
              height:50,
              borderRadius:"14px",
              background:
                "linear-gradient(135deg,#1976d2,#42a5f5)",
              display:"flex",
              alignItems:"center",
              justifyContent:"center",
            }}
          >

            <Face
              sx={{
                color:"#fff",
                fontSize:32,
              }}
            />

          </Box>


          <Box>

            <Typography
              variant="h6"
              sx={{
                fontWeight:800,
                color:"#1976d2",
                lineHeight:1.2,
              }}
            >
              Face Attendance AI
            </Typography>


            <Typography
              variant="caption"
              color="text.secondary"
            >
              Intelligent Employee Recognition Platform
            </Typography>


          </Box>


        </Box>




        {/* RIGHT SECTION */}


        <Box
          sx={{
            display:"flex",
            alignItems:"center",
            gap:1.5,
          }}
        >



          {/* CAMERA STATUS */}

          <Chip
            icon={<CameraAlt />}
            label="Camera Active"
            color="success"
            variant="outlined"
            size="small"
          />



          {/* SERVER STATUS */}

          <Chip
            icon={<Wifi />}
            label="Backend Online"
            color="success"
            variant="outlined"
            size="small"
          />



          {/* NOTIFICATIONS */}

          <Tooltip title="Notifications">

            <IconButton>

              <Badge
                badgeContent={0}
                color="error"
              >

                <Notifications />

              </Badge>

            </IconButton>

          </Tooltip>



          {/* ADMIN PROFILE */}

          <Tooltip title="Administrator Profile">

            <Avatar
              sx={{
                bgcolor:"#1976d2",
                width:42,
                height:42,
                fontWeight:700,
                cursor:"pointer",
              }}
            >
              M
            </Avatar>

          </Tooltip>



        </Box>


      </Toolbar>

    </AppBar>

  );
}