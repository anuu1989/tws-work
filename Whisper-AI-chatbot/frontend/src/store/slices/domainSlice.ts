import { createSlice } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";

export type Domain = "bank" | "public";

interface DomainState {
  selectedDomain: Domain | null;
}

const initialState: DomainState = {
  selectedDomain: null, // null means domain not selected yet
};

const domainSlice = createSlice({
  name: "domain",
  initialState,
  reducers: {
    setDomain: (state, action: PayloadAction<Domain>) => {
      state.selectedDomain = action.payload;
      console.log(`Domain selected: ${action.payload}`);
    },
    resetDomain: (state) => {
      state.selectedDomain = null;
      console.log("Domain reset");
    },
  },
});

export const { setDomain, resetDomain } = domainSlice.actions;
export default domainSlice.reducer;
