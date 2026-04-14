# SolarPulse AI - Zoomable Panel Layout Guide

## 🎨 New Features: Interactive Zoomable Panel Layout

### **Overview**
The Panel Layout page has been enhanced with interactive zoomable drawings and optimizer-specific details as per your requirements.

---

## 🎯 **Key Features Implemented**

### **1. Zoomable Panel Layout**

**Zoom Controls:**
- **➕ Zoom In**: Increase zoom level (up to 3.0x)
- **➖ Zoom Out**: Decrease zoom level (down to 0.5x)
- **↺ Reset**: Reset zoom and pan to default
- **Zoom Level Indicator**: Shows current zoom level

**Pan Controls:**
- **← Left**: Move view left
- **→ Right**: Move view right
- **↑ Up**: Move view up
- **↓ Down**: Move view down

**Interactive Features:**
- Hover effect on panels (scale up on hover)
- Visual feedback with color-coded status indicators
- Responsive grid that scales with zoom level
- Use sidebar dropdown to select optimizers

### **2. Three Drawing Types**

**Physical Drawing:**
- Shows physical layout of the selected optimizer with 2 panels
- Displays 2:1 configuration (1 optimizer between 2 panels)
- Professional technical diagram with color-coded components
- Shows connection lines between panels and optimizer
- Automatically updates based on selected optimizer

**Logical Drawing:**
- Shows logical data flow diagram
- Displays input nodes (IN 1, IN 2) from panels
- Shows optimizer processing node in center
- Displays output node (OUT) to inverter
- Professional flowchart-style diagram
- Automatically updates based on selected optimizer

**Electrical Drawing:**
- Shows electrical schematic diagram
- Displays DC input terminals (DC+, DC-)
- Shows MPPT tracking sections (MPPT1, MPPT2)
- Displays DC-DC converter
- Shows DC output connection
- Professional electrical schematic with component labels
- Automatically updates based on selected optimizer

### **3. Optimizer-Specific Energy Data**

**Date Range Selection:**
- Calendar picker for selecting date range
- Default: Last 7 days
- Can select any range up to current date

**Energy Data Display:**
- Daily energy generation for selected optimizer
- Table showing date and energy (Wh)
- Summary with total energy and average daily energy

### **4. Site Information Display**

**Site Details:**
- Site Name
- Site ID
- Capacity (kW)
- Total Panels
- Total Optimizers
- Status

---

## 📱 **How to Use**

### **Step 1: Navigate to Panel Layout**
1. Login to SolarPulse AI
2. Select a site from the sidebar
3. Click "Panel Layout" in the navigation

### **Step 2: Use Zoom Controls**
1. **Zoom In**: Click "➕ Zoom In" button
2. **Zoom Out**: Click "➖ Zoom Out" button
3. **Pan**: Use arrow buttons to move the view
4. **Reset**: Click "↺ Reset" to return to default view

### **Step 3: Select Optimizer**
1. **Use the optimizer dropdown** in the sidebar to select an optimizer
2. Panels show hover effects for visual feedback
3. The selected optimizer's drawings and data will display in the sidebar

### **Step 4: View Drawings**
1. Select drawing type from the sidebar:
   - Physical Drawing
   - Logical Drawing
   - Electrical Drawing
2. The drawing placeholder will update based on selection

### **Step 5: View Energy Data**
1. Select date range using the calendar
2. Energy data table will update automatically
3. View total and average energy summary

### **Step 6: View Site Information**
- Site information is always visible in the sidebar
- Shows key site metrics and status

---

## 🎨 **Layout Structure**

### **Main Area (Left - 2/3 width):**
- Zoom controls (top)
- Inverter selection
- Interactive panel grid (String 1)
- Interactive panel grid (String 2)

### **Sidebar (Right - 1/3 width):**
- Optimizer selection dropdown
- Drawing type selection (radio buttons)
- Professional technical diagram display
- Date range selector
- Energy data table
- Site information card

---

## 🖼️ **Diagram Implementation**

### **Current State:**
- Professional technical diagrams are generated programmatically using Plotly
- Three diagram types: Physical, Logical, and Electrical
- Diagrams automatically update based on selected optimizer
- No need for external image files

### **Diagram Features:**

**Physical Drawing:**
- Shows 2:1 panel configuration
- Color-coded components (panels in blue, optimizer in orange)
- Connection lines between components
- Professional technical drawing style

**Logical Drawing:**
- Flowchart-style data flow diagram
- Input nodes, processing node, output node
- Color-coded by function (green for inputs, orange for processing, blue for output)
- Clear logical connections

**Electrical Drawing:**
- Schematic-style electrical diagram
- DC input terminals, MPPT sections, DC-DC converter, DC output
- Component labels and voltage indicators
- Professional electrical schematic appearance

### **Customizing Diagrams:**

If you want to use your own drawing images instead of programmatic diagrams:

1. Create a folder for drawings:
   ```
   data/drawings/
   ├── physical/
   │   ├── OPT-001.png
   │   ├── OPT-002.png
   │   └── ...
   ├── logical/
   │   ├── OPT-001.png
   │   ├── OPT-002.png
   │   └── ...
   └── electrical/
       ├── OPT-001.png
       ├── OPT-002.png
       └── ...
   ```

2. Modify the diagram functions to load images:
   ```python
   def create_physical_diagram(optimizer_id):
       drawing_path = f"data/drawings/physical/{optimizer_id}.png"
       if os.path.exists(drawing_path):
           st.image(drawing_path, use_container_width=True)
       else:
           # Use programmatic diagram
           # ... existing code ...
   ```

---

## 🔧 **Customization Options**

### **Change Zoom Range:**
```python
# In the zoom controls, modify these values:
st.session_state.zoom_level = min(st.session_state.zoom_level + 0.2, 3.0)  # Max zoom
st.session_state.zoom_level = max(st.session_state.zoom_level - 0.2, 0.5)  # Min zoom
```

### **Change Pan Step Size:**
```python
# In the pan controls, modify the step size:
st.session_state.pan_x -= 50  # Change 50 to desired pixels
```

### **Modify Grid Layout:**
```python
# In create_zoomable_panel_grid(), modify:
grid_size = max(9, int(9 * zoom))  # Change 9 to desired columns
```

---

## 📊 **Data Integration**

### **Real Energy Data:**
Currently using sample random data. To integrate real data:

```python
# Replace the sample energy data generation with:
if not all_optimizer_df.empty:
    optimizer_data = all_optimizer_df[
        (all_optimizer_df['optimizer_id'] == selected_optimizer) &
        (all_optimizer_df['date'] >= str(start_date)) &
        (all_optimizer_df['date'] <= str(end_date))
    ]
    # Process and display real data
```

---

## 🎯 **Session State Variables**

The following session state variables are used:

- `zoom_level`: Current zoom level (default: 1.0)
- `pan_x`: Horizontal pan offset (default: 0)
- `pan_y`: Vertical pan offset (default: 0)
- `selected_optimizer`: Currently selected optimizer ID
- `selected_drawing_type`: Currently selected drawing type

---

## 🐛 **Troubleshooting**

### **Issue: Zoom not working**
- **Solution**: Check browser console for JavaScript errors
- **Solution**: Ensure session state is initialized correctly

### **Issue: Drawings not displaying**
- **Solution**: Diagrams are generated programmatically - ensure Plotly is installed
- **Solution**: Check browser console for JavaScript errors
- **Solution**: Verify optimizer ID format is correct (OPT-XXX)

### **Issue: Energy data not accurate**
- **Solution**: Currently using sample data - integrate real data as shown in "Data Integration" section

### **Issue: Layout not responsive**
- **Solution**: The layout uses Streamlit columns - should adapt automatically
- **Solution**: Try resizing browser window

---

## 🎉 **Summary**

The Panel Layout page now includes:

✅ **Zoomable panel grid** with zoom in/out and pan controls  
✅ **Three professional diagram types** (Physical, Logical, Electrical)  
✅ **Programmatic technical diagrams** using Plotly  
✅ **Optimizer selection** via dropdown  
✅ **Date range selection** for energy data  
✅ **Energy data display** with summary statistics  
✅ **Site information** display in sidebar  
✅ **Interactive hover effects** on panels  
✅ **Color-coded status indicators**  
✅ **Responsive two-column layout**  
✅ **Automatic diagram updates** based on selected optimizer  

---

## 📝 **Next Steps**

Optional enhancements:

1. **Integrate real energy data** from your data source
2. **Customize zoom/pan ranges** if needed
3. **Add custom drawing images** if preferred over programmatic diagrams
4. **Add more drawing types** if required
5. **Test on mobile devices** for responsiveness

---

**Last Updated**: April 11, 2026
**Version**: 2.1
