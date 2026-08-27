import React from "react";
import { useParams } from "react-router-dom";

function EmployeeProfile() {
  const { id } = useParams();

  return (
    <div>
      <h1>Employee Profile</h1>
      <p>Employee ID: {id}</p>

      <p>
        Employee details, face data, attendance summary,
        and profile information will appear here.
      </p>
    </div>
  );
}

export default EmployeeProfile;