import "./GlobalComponents.css"

function SearchBar ({search, setSearch}) {
    return (
    <>
    <div className="SearchComponent">
        <h1>Faculty Directory</h1>
        <p className='desrciptionText'>Discover researchers across our Higher Education network</p>
        <div className="inputGroup" >
            <img src = "./images/images.png" className= "img-fluid searchIcon" alt= "search-bar Image"></img>
            <input className = "form-control rounded-pill searchBar" placeholder="Search faculty..." value = {search} onChange={(event) => setSearch(event.target.value)}></input>
        </div>
    </div>
    </>
    )

}

export default SearchBar; 