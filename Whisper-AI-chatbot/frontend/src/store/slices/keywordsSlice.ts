import { createSlice } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";

export interface KeywordData {
  keyword: string;
  confidence: number;
  category: string;
}

interface KeywordsState {
  keywords: KeywordData[];
}

const initialState: KeywordsState = {
  keywords: [],
};

const keywordsSlice = createSlice({
  name: "keywords",
  initialState,
  reducers: {
    addKeywords: (state, action: PayloadAction<KeywordData[]>) => {
      const MAX_KEYWORDS = 6;
      const newKeywords = action.payload;

      const existingKeywordsMap = new Map(
        state.keywords.map((k) => [k.keyword, k])
      );

      // Add or update keywords
      newKeywords.forEach((newKeyword) => {
        if (existingKeywordsMap.has(newKeyword.keyword)) {
          const existingKeyword = existingKeywordsMap.get(newKeyword.keyword)!;
          if (newKeyword.confidence > existingKeyword.confidence) {
            const index = state.keywords.findIndex(
              (k) => k.keyword === newKeyword.keyword
            );
            state.keywords[index] = newKeyword;
          }
        } else {
          state.keywords.push(newKeyword);
        }
      });

      state.keywords.sort((a, b) => b.confidence - a.confidence);

      // Limit to MAX_KEYWORDS - keep highest confidence (newest tend to have high confidence)
      if (state.keywords.length > MAX_KEYWORDS) {
        const removed = state.keywords.length - MAX_KEYWORDS;
        state.keywords = state.keywords.slice(0, MAX_KEYWORDS);
        console.log(
          `Limited keywords to ${MAX_KEYWORDS}, removed ${removed} lowest-confidence ones`
        );
      }
    },
    clearKeywords: (state) => {
      state.keywords = [];
    },
    removeKeyword: (state, action: PayloadAction<string>) => {
      state.keywords = state.keywords.filter(
        (k) => k.keyword !== action.payload
      );
    },
  },
});

export const { addKeywords, clearKeywords, removeKeyword } =
  keywordsSlice.actions;
export default keywordsSlice.reducer;
