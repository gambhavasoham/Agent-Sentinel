import axios from "axios";

const API = axios.create({
  baseURL: "http://localhost:8000"
});

export const getSummary = () => API.get("/api/summary");
export const getActivities = () => API.get("/api/activities");
export const getAlerts = () => API.get("/api/alerts");
export const analyseActivity = (data) => API.post("/api/analyse", data);