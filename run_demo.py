from pipeline.poll import run_poll
from storage.db import get_latest_pulse

if __name__ == "__main__":
    print("🚀 Customer Pulse AI — Week 4 Demo\n")
    run_poll()

    print("\n📊 生成的 Client Pulse（沙箱结果）：")
    for client in ["AcmeCorp", "BetaInc", "GammaTech"]:
        pulse = get_latest_pulse(client)
        if pulse:
            print(f"\n─── {client} ───")
            print(f"Summary: {pulse.summary}")
            print(f"Risks: {pulse.risks}")
            print(f"Sentiment: {pulse.sentiment_score:.1f}")
            print(f"Action Items ({len(pulse.action_items)}):")
            for a in pulse.action_items:
                print(f"   • {a.task} (owner: {a.owner or 'TBD'})")
            print(f"Source stats: {pulse.source_stats}")