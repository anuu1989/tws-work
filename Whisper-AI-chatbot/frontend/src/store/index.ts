import { configureStore } from "@reduxjs/toolkit";
import keywordsReducer from "./slices/keywordsSlice";
import conversationReducer from "./slices/conversationSlice";
import feeReducer from "./slices/feeSlice";
import domainReducer from "./slices/domainSlice";

export const store = configureStore({
  reducer: {
    keywords: keywordsReducer,
    conversation: conversationReducer,
    fee: feeReducer,
    domain: domainReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
