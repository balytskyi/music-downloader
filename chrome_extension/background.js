chrome.browserAction.onClicked.addListener(onClick);

function onClick(tab) {	
	var baseUrl = "http://127.0.0.1:5000/download";
	var body = {
		"url": tab.url
	};

    var request = new XMLHttpRequest();
    request.onreadystatechange = function() {
        if (this.readyState === XMLHttpRequest.DONE && this.status !== 202) {
            alert("Sorry! Status: "+ this.status);
        }
    }

	request.open("POST", baseUrl, true);
	request.timeout = 1000;
    request.setRequestHeader("Content-type", "application/json;charset=UTF-8");
	request.send(JSON.stringify(body));
}