#!/bin/bash
# Monitor chunk-based STT evaluation progress

echo "Monitoring chunk-based STT evaluation..."
echo "Started at: $(date)"
echo ""

while true; do
    clear
    echo "============================================================"
    echo "CHUNK-BASED STT EVALUATION PROGRESS"
    echo "============================================================"
    echo "Time: $(date '+%H:%M:%S')"
    echo ""
    
    # Check if log file exists
    if [ -f evaluation/results/stt_chunked_full_log.txt ]; then
        # Count completed conversations
        completed=$(grep -c "PROGRESS:" evaluation/results/stt_chunked_full_log.txt 2>/dev/null || echo "0")
        echo "Conversations completed: $completed / 10"
        echo ""
        
        # Show last few lines
        echo "Recent activity:"
        tail -10 evaluation/results/stt_chunked_full_log.txt | grep -E "(CONVERSATION|Chunk|PROGRESS|OpenAI|Groq)" || echo "Processing..."
    else
        echo "Waiting for evaluation to start..."
    fi
    
    # Check if results file exists (means it's done)
    if [ -f evaluation/results/stt_chunked_evaluation_full_results.json ]; then
        echo ""
        echo "✅ EVALUATION COMPLETE!"
        break
    fi
    
    sleep 30
done
