import { useNavigate, useLocation } from "react-router-dom";

import {
  Box,
  Typography,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Divider,
} from "@mui/material";

import {
  Dashboard,
  People,
  AccessTime,
  Face,
  Assessment,
  Settings,
} from "@mui/icons-material";


const menuItems = [
  {
    label: "Dashboard",
    path: "/",
    icon: <Dashboard />,
  },
  {
    label: "Employees",
    path: "/employees",
    icon: <People />,
  },
  {
    label: "Attendance",
    path: "/attendance",
    icon: <AccessTime />,
  },
  {
    label: "Live Recognition",
    path: "/live",
    icon: <Face />,
  },
  {
    label: "Reports",
    path: "/reports",
    icon: <Assessment />,
  },
  {
    label: "Settings",
    path: "/settings",
    icon: <Settings />,
  },
];


export default function Sidebar() {

  const navigate = useNavigate();
  const location = useLocation();


  return (

    <Box
      sx={{
        width:280,
        minHeight:"100vh",
        background:"#ffffff",
        borderRight:"1px solid #e5e7eb",
        p:2,
      }}
    >


      {/* LOGO */}

      <Box
        sx={{
          display:"flex",
          alignItems:"center",
          gap:1.5,
          mb:3,
        }}
      >

        <Box
          sx={{
            width:42,
            height:42,
            borderRadius:"12px",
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
              fontSize:28,
            }}
          />

        </Box>


        <Box>

          <Typography
            variant="subtitle1"
            fontWeight={800}
            color="primary"
          >
            Face Attendance
          </Typography>


          <Typography
            variant="caption"
            color="text.secondary"
          >
            AI Management System
          </Typography>

        </Box>


      </Box>


      <Divider sx={{mb:2}} />


      {/* MENU */}

      <List>

        {menuItems.map((item)=>{

          const active =
            location.pathname === item.path;


          return (

            <ListItemButton
              key={item.label}
              onClick={()=>navigate(item.path)}

              sx={{

                borderRadius:2,
                mb:1,

                backgroundColor:
                  active
                  ? "primary.main"
                  : "transparent",

                color:
                  active
                  ? "#fff"
                  : "text.primary",


                "&:hover":{
                  backgroundColor:
                    active
                    ? "primary.dark"
                    : "action.hover",
                },

                "& .MuiListItemIcon-root":{
                  color:
                    active
                    ? "#fff"
                    : "primary.main",
                }

              }}
            >


              <ListItemIcon>

                {item.icon}

              </ListItemIcon>


              <ListItemText
                primary={item.label}
              />


            </ListItemButton>

          );

        })}

      </List>


    </Box>

  );
}