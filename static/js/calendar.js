document.addEventListener("DOMContentLoaded", function () {
    const calendar = document.getElementById("calendar");
    const monthYear = document.getElementById("monthYear");
    const prevBtn = document.getElementById("prevMonth");
    const nextBtn = document.getElementById("nextMonth");

    let currentDate = new Date();

    const initCalendar = async () => {
        prevBtn.addEventListener('click', showPreviousMonth);
        nextBtn.addEventListener('click', showNextMonth);
        await generateCalendar(currentDate.getFullYear(), currentDate.getMonth());
    };

    const updateCycleSummary = (data) => {
        const summaryData = data || {};
        document.getElementById('currentPhase').textContent = summaryData.current_phase || 'Not available';
        document.getElementById('cycleDay').textContent = summaryData.cycle_day || '-';
        document.getElementById('nextPeriod').textContent = summaryData.next_period_start || '-';
        document.getElementById('avgCycle').textContent = summaryData.avg_cycle_length || '-';

        const notesContainer = document.getElementById('phaseNotes');
        notesContainer.innerHTML = (summaryData.phase_notes || []).map(note => 
            `<div class="phase-note">📌 ${note}</div>`
        ).join('');
    };

    const generateCalendar = async (year, month) => {
        clearCalendar();
        updateMonthHeader(year, month);
        createDayHeaders(); 

        try {
            const cycleData = await fetchCycleData(year, month);
            updateCycleSummary(cycleData?.summary || {});
            populateCalendarDays(year, month, cycleData);
        } catch (error) {
            console.error('Error generating calendar:', error);
            updateCycleSummary({});
        }
    };

    const clearCalendar = () => calendar.innerHTML = '';

    const updateMonthHeader = (year, month) => {
        monthYear.textContent = new Date(year, month).toLocaleDateString('en-US', {
            month: 'long', 
            year: 'numeric'
        });
    };

    const createDayHeaders = () => {
        const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
        days.forEach(day => {
            const header = document.createElement("div");
            header.className = "header";
            header.textContent = day;
            calendar.appendChild(header);
        });
    };

    const fetchCycleData = async (year, month) => {
        try {
            const response = await fetch(`/api/cycle-dates?year=${year}&month=${month}`);
            if (!response.ok) throw new Error('Network error');
    
            const data = await response.json();
            console.log("Fetched Cycle Data:", data);  // ✅ Debugging Step
    
            return data;
        } catch (error) {
            console.error('Fetch error:', error);
            return { menstruation: [], ovulation: [], fertile: [], safe: [], summary: {} };
        }
    };
    
    

    const populateCalendarDays = (year, month, cycleData) => {
        const { startDayOfWeek, daysInMonth } = getMonthStructure(year, month);

        // Add empty boxes for days before the 1st of the month
        addPaddingDays(startDayOfWeek);

        for (let day = 1; day <= daysInMonth; day++) {
            const date = new Date(year, month, day);
            const dateStr = date.toISOString().split('T')[0];

            const dayElement = createDayElement(day, dateStr, cycleData);
            calendar.appendChild(dayElement);
        }
    };

    const getMonthStructure = (year, month) => {
        const firstDay = new Date(year, month, 1);
        return {
            startDayOfWeek: firstDay.getDay(),
            daysInMonth: new Date(year, month + 1, 0).getDate()
        };
    };

    const addPaddingDays = (startDay) => {
        for (let i = 0; i < startDay; i++) {
            let emptyDiv = document.createElement("div");
            emptyDiv.className = "empty";
            calendar.appendChild(emptyDiv);
        }
    };

    const createDayElement = (dayNum, dateStr, data) => {
        const dayDiv = document.createElement("div");
        dayDiv.className = "day";
        dayDiv.textContent = dayNum; // ✅ Only show the numeric day
        dayDiv.dataset.date = dateStr; // ✅ Keep this for tracking but don't display it
    
        // ✅ Apply phase-specific classes
        if (data.menstruation?.includes(dateStr)) {
            dayDiv.classList.add("menstruation");
        }
        if (data.ovulation?.includes(dateStr)) {
            dayDiv.classList.add("ovulation");
        }
        if (data.fertile?.includes(dateStr)) {
            dayDiv.classList.add("fertile");
        }
        if (data.safe?.includes(dateStr)) {
            dayDiv.classList.add("safe-day");
        }
    
        return dayDiv;
    };
    

    const showPreviousMonth = () => {
        currentDate.setMonth(currentDate.getMonth() - 1);
        generateCalendar(currentDate.getFullYear(), currentDate.getMonth());
    };

    const showNextMonth = () => {
        currentDate.setMonth(currentDate.getMonth() + 1);
        generateCalendar(currentDate.getFullYear(), currentDate.getMonth());
    };

    initCalendar();
});
