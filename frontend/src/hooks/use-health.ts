import { useQuery } from "@tanstack/react-query";
import { getHealth } from "../services/health";

export const useHealth = () => {
  return useQuery({ queryKey: ["health"], queryFn: ({ signal }) => getHealth(signal) });
};
