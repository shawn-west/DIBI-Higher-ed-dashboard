import {useState} from "react";
import './FilterSelection.css'
function FilterSelection({
    label,
    options,
    isActive,
    onToggle,
    checkbox_items,
    setCheckbox
}){
   
    
    const [search, setSearch] = useState("")
    
    
    return (
        <div> 
            <button className="form-control combobox-toggle" type="button" onClick={onToggle}>
                    <div className="combobox-value labelStyle">{label}<img src = "./images/DropdownArrow.png" className="DropDownImage" alt="dropdown image arrow" /></div>
                    </button>
                    
                    {isActive && <div className="filterDropdown-menu">
                        <input type="text" className="form-control combobox-search-input" placeholder="Search" autoComplete="on" value={search} 
                        onChange={(event)=> setSearch(event.target.value)}/>
                       
                        {options.filter(option => option.toLowerCase().includes(search.toLowerCase())).map(selected_item => 
                        <label key={selected_item} className="CheckboxLabel">
                            <input type="checkbox" col="3" checked={checkbox_items.includes(selected_item)} onChange={() => setCheckbox((previousState) => previousState.includes(selected_item)
                            ? (previousState.filter(checkbox_items => checkbox_items !== selected_item)) 
                            : ([...previousState, selected_item]))
                 }/>  {selected_item}</label>)}</div>}

                        
        </div>
    ) 
}
export default FilterSelection