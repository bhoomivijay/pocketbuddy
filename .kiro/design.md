# PocketBuddy Design System

## Design Goal

PocketBuddy is an AI-powered student life companion.

The product should feel:

- Calm
- Intelligent
- Helpful
- Lightweight
- Student-friendly

The product should NOT feel:

- Like a finance dashboard
- Like a productivity SaaS
- Like a college ERP
- Like an analytics platform

---

## Core Principle

The AI recommendation is the primary experience.

Everything else exists to provide context.

Priority:

1. Recommendation
2. Time
3. Money
4. Energy
5. Historical Data

---

## Visual Language

Style References:

- Google Calendar
- Notion
- Linear
- Apple

Background:
#FFFFFF

Surface:
#FAFBFC

Primary:
#4A90E2

Primary Light:
#EAF4FF

Success:
#34C759

Warning:
#F5A524

Text Primary:
#1F2937

Text Secondary:
#6B7280

---

## Layout Rules

- Mobile-first
- Flat navigation
- No nested menus
- Maximum one primary action per screen
- Maximum one chart per screen
- Maximum four cards above the fold
- Use whitespace aggressively

---

## Card Rules

Border Radius:
20px

Padding:
24px

Shadow:
Subtle

Cards should contain:

- Insight
OR
- Action

Never both analytics and insight in the same card.

---

## Navigation

Primary Navigation:

- Today
- Plan
- Money
- Energy
- Buddy
- Profile

---

## Today

Purpose:

What should I do right now?

Must Contain:

- Greeting
- Recommendation Hero Card
- Free Time Summary
- Budget Summary
- Energy Summary

The recommendation card is always the largest component.

---

## Plan

Purpose:

When am I free?

Must Contain:

- Today's Timeline
- Free Slots
- Weekly Schedule
- Suggested Activities

---

## Money

Purpose:

Can I afford it?

Must Contain:

- Remaining Budget
- Savings Goal
- AI Insight
- Recent Transactions

Avoid financial analytics overload.

---

## Energy

Purpose:

How am I doing?

Must Contain:

- Energy Score
- Daily Check-in
- Contextual Insight

Do not build a fitness tracker.

---

## Buddy

Purpose:

Ask anything.

Must Contain:

- Chat Interface
- Suggested Questions
- Context-Aware Responses

---

## Anti-Clutter Rules

Before generating UI:

- Remove unnecessary cards
- Merge duplicate information
- Prefer insights over metrics
- Prefer actions over analytics
- Prioritize readability
- Pass the 5-second understanding test