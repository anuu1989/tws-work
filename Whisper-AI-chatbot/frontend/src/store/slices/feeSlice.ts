import { createSlice } from "@reduxjs/toolkit";

interface FeesState {
  isVisible: boolean;
}

const initialState: FeesState = {
  isVisible: false,
};

const feeSlice = createSlice({
  name: "billing",
  initialState,
  reducers: {
    showFees: (state) => {
      state.isVisible = true;
    },
    hideFees: (state) => {
      state.isVisible = false;
    },
    resetFees: (state) => {
      state.isVisible = false;
    },
  },
});

export const { showFees, hideFees, resetFees } = feeSlice.actions;
export default feeSlice.reducer;
