import React from 'react';

export class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { hasError: false, error: null };
    }

    static getDerivedStateFromError(error) {
        return { hasError: true, error };
    }

    componentDidCatch(error, errorInfo) {
        console.error("ErrorBoundary caught error:", error, errorInfo);
    }

    render() {
        if (this.state.hasError) {
            return (
                <div className="bg-dark-card border border-red-900 rounded-lg p-4 text-red-500">
                    <h3 className="font-bold">Component Error</h3>
                    <p className="text-xs mt-1">{this.state.error?.message}</p>
                </div>
            );
        }
        return this.props.children;
    }
}
